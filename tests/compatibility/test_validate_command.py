"""compatibility.json's form: what a run refuses before it picks anything."""

import json

import pytest

from compatibility_tool.document import problems
from compatibility_world import CONTEXT_IRI, CRATE, VOCABULARY, engine_document

ADAPTER = "https://github.com/the-cascade-protocol/adapter"


def refused(directory, **document):
    return "\n".join(problems(directory, {"@context": CONTEXT_IRI, **engine_document([ADAPTER], **document)}))


class TestWhatARepositorysCompatibilityJsonMaySay:
    """What a repository's compatibility.json may say · compatibility.json, vocab/compatibility.context.jsonld

    An engine, an adapter, a runtime and a vocabulary each commit a `compatibility.json` naming what it must pass with
    and, for an engine or a runtime, its hosts. A file of no known form is refused before anything runs.
    """

    class TestGivenAnAdapterWithNoCompatibilityJson:
        """given an adapter with no `compatibility.json`"""

        def test_is_nothing_to_check_not_a_pass(self, world):
            """is nothing to check, not a pass"""
            adapter = world.clone("adapter")
            world.clone(VOCABULARY)
            said = world.tool(adapter)
            assert "lists no counterpart: nothing to check" in said
            assert "\nPASS\n" not in said

    class TestGivenAFileOfNeitherForm:
        @pytest.mark.parametrize(
            "overrides, says",
            [
                pytest.param({"command": None}, "carries setup and command", id="a host carrying no command"),
                pytest.param(
                    {"mustPassWith": "https://example.org/x"}, "written as a JSON array", id="entries not a list"
                ),
            ],
        )
        def test_is_refused(self, tmp_path, overrides, says):
            assert says in refused(tmp_path, **overrides)

    class TestGivenAnEnginesFileNamingNoHost:
        """given an engine's file naming no host"""

        def test_is_refused_saying_an_engine_names_one(self, tmp_path):
            """is refused, saying an engine names one"""
            said = refused(tmp_path, host=None)
            assert "names at least one host" in said
            assert "not a key the context defines" not in said

    class TestGivenAnAdaptersFileCarryingSetupOrCommand:
        """given an adapter's file carrying setup or command"""

        def test_is_refused(self, tmp_path):
            (tmp_path / CRATE).write_text("{}", encoding="utf-8")
            document = {"@context": CONTEXT_IRI, "mustPassWith": [ADAPTER], "command": ["node", "cli.js"]}
            assert "an adapter's compatibility.json carries no" in "\n".join(problems(tmp_path, document))

    class TestGivenACounterpartNamedCascadeBridgeSpec:
        """given a counterpart named `cascade-bridge-spec`"""

        def test_is_refused(self, tmp_path):
            said = refused(tmp_path, mustPassWith=["https://github.com/the-cascade-protocol/cascade-bridge-spec"])
            assert "No repository in mustPassWith is named cascade-bridge-spec" in said

    class TestGivenARuntimesFile:
        """given a runtime's file"""

        def test_is_refused_where_it_names_counterparts(self, tmp_path):
            (tmp_path / "cascade-runtime.json").write_text(
                json.dumps({"vocabulary": {"repository": ADAPTER}, "adapters": []}), encoding="utf-8"
            )
            document = {"@context": CONTEXT_IRI, **engine_document([], mustPassWith=[ADAPTER])}
            assert "names no mustPassWith" in "\n".join(problems(tmp_path, document))

    class TestGivenAVocabularyNamingNoRuntime:
        def test_is_refused_so_an_adapter_typed_wrongly_is_not_passed(self, tmp_path):
            """is refused, so an adapter typed wrongly is not passed"""
            (tmp_path / CRATE).write_text('{"@graph": [{"@id": "./", "@type": "Dataset"}]}', encoding="utf-8")
            assert "names a runtime in mustPassWith" in "\n".join(problems(tmp_path, {"@context": CONTEXT_IRI}))
