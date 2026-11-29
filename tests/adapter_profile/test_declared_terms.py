from rdflib import URIRef

import declared_terms
from _terms import BRIDGE


class TestTermsAnAdapterMayWrite:
    """Terms an adapter may write · adapter/profile/must/declared_terms.py, vocab/bridge.ttl

    A `bridge:` term means something only once `vocab/bridge.ttl` declares it, so a misspelled one in a crate or a
    manifest is reported instead of being silently ignored.
    """

    class TestGivenABridgeTermTheVocabularyDoesNotDeclare:
        """given a `bridge:` term the vocabulary does not declare"""

        def test_reports_a_crate_carrying_a_bridge_term_the_vocabulary_does_not_declare(self, crate):
            crate.graph.add((crate.root, BRIDGE.mappings, URIRef("https://example.org/a-typo")))
            assert "bridge:mappings is not a term" in "\n".join(declared_terms.undeclared(crate))
