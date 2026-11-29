from rdflib import Literal, URIRef

import digests
from _terms import SCHEMA

INPUT_SET = "fixtures/in/example-0001.xml"


def entity(crate, relative):
    return URIRef((crate.adapter / relative).resolve().as_uri())


class TestDigestsACrateRecords:
    """Digests a crate records · adapter/profile/must/digests.py

    A crate may record a `sha256` of a committed file and the digest a publisher gave for a copy of theirs. The two
    failures mean different things, and the report says which.
    """

    class TestGivenASha256ThatIsNotTheFiles:
        """given a `sha256` that is not the file's"""

        def test_blames_the_crate(self, crate):
            crate.graph.set((entity(crate, INPUT_SET), SCHEMA.sha256, Literal("0" * 64)))
            assert "the crate's sha256 is not this file's" in "\n".join(digests.mismatches(crate))

    class TestGivenADigestRecordedOnAFileThatIsNotThere:
        def test_reports_it_without_comparing_it(self, crate):
            crate.graph.set((entity(crate, "fixtures/in/not-there.xml"), SCHEMA.sha256, Literal("0" * 64)))
            found = "\n".join(digests.mismatches(crate))
            assert "not-there.xml: the crate records a crate's sha256 for a file that is not there" in found
            assert "is not this file's" not in found
