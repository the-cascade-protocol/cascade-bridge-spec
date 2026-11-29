import json
import socket
from pathlib import Path

import pytest
from rdflib import Graph, URIRef
from rdflib.compare import to_isomorphic
from rdflib.namespace import RDF

import _crate
from _terms import BRIDGE
from adapter_profile_world import FIXTURE

SAVED_GRAPHS = Path(__file__).parent / "crate_graphs"
SAVED_BASE = "https://crate.example/"
PUBLISHED_ENTRIES = Path(__file__).parent / "published_context_entries.json"


@pytest.fixture
def no_network(monkeypatch):
    def refused(*arguments, **keywords):
        raise OSError("the network is denied to this test")

    monkeypatch.setattr(socket, "getaddrinfo", refused)
    monkeypatch.setattr(socket.socket, "connect", refused)
    monkeypatch.setattr(socket.socket, "connect_ex", refused)


class TestCheckingAnAdapterPackageAgainstTheProfile:
    """Checking an adapter package against the profile · rocrate-validator, adapter/profile/must/

    An adapter package conforms when `rocrate-validator` passes it against RO-Crate 1.2 and this profile. Each `.ttl` or
    `.py` file under `adapter/profile/must/` is one requirement, and a requirement that could not be checked fails the
    package and says why.
    """

    class TestGivenACrateWhoseContextNamesTheRoCrateContextByItsWebAddress:
        """given a crate whose context names the RO-Crate context by its web address"""

        def test_reads_the_crate_without_opening_a_network_connection(self, no_network):
            crate = _crate.load(FIXTURE)

            assert crate.root == URIRef(FIXTURE.resolve().as_uri() + "/")
            assert (crate.root, RDF.type, BRIDGE.Adapter) in crate.graph

        def test_reads_the_synthetic_adapters_crate_into_the_statements_the_published_context_gives(self):
            saved = SAVED_GRAPHS / "fixtures-synthetic-adapter.nt"

            assert to_isomorphic(_crate.parsed(FIXTURE / "ro-crate-metadata.json", SAVED_BASE)) == to_isomorphic(
                Graph().parse(saved, format="nt")
            )

    class TestGivenACrateThatNeedsMoreThanTheContextTheLoaderReadsOffline:
        """given a crate that needs more than the context the loader reads offline"""

        def test_refuses_a_term_the_read_terms_do_not_define(self, tmp_path):
            crate_file = tmp_path / "ro-crate-metadata.json"
            crate_file.write_text(
                json.dumps({"@context": [_crate.RO_CRATE_CONTEXT], "@graph": [{"@id": "./", "birthDate": "1970"}]}),
                encoding="utf-8",
            )

            with pytest.raises(ValueError, match="birthDate"):
                _crate.parsed(crate_file, SAVED_BASE)

        def test_refuses_a_context_named_by_any_other_web_address(self, tmp_path):
            crate_file = tmp_path / "ro-crate-metadata.json"
            crate_file.write_text(
                json.dumps({"@context": "https://example.org/context", "@graph": [{"@id": "./"}]}), encoding="utf-8"
            )

            with pytest.raises(ValueError, match="https://example.org/context"):
                _crate.parsed(crate_file, SAVED_BASE)

        def test_refuses_an_import_of_a_web_address(self, tmp_path, no_network):
            crate_file = tmp_path / "ro-crate-metadata.json"
            crate_file.write_text(
                json.dumps(
                    {
                        "@context": [_crate.RO_CRATE_CONTEXT, {"@import": "https://example.org/import"}],
                        "@graph": [{"@id": "./"}],
                    }
                ),
                encoding="utf-8",
            )

            with pytest.raises(ValueError, match=r"imports https://example.org/import at \$\.@context\[1\]\.@import"):
                _crate.parsed(crate_file, SAVED_BASE)

    class TestGivenTheReadTermsFile:
        """given the read terms file"""

        def test_gives_every_term_the_entry_the_published_context_gives_it(self):
            terms = json.loads(_crate.RO_CRATE_TERMS.read_text(encoding="utf-8"))["@context"]
            published = json.loads(PUBLISHED_ENTRIES.read_text(encoding="utf-8"))

            assert terms == published
