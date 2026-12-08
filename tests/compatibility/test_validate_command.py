"""compatibility.json's form: what a run refuses before it picks anything."""

import json

import pytest

from compatibility_tool.document import problems
from compatibility_world import CONTEXT_IRI, a_host

RUNTIME = "https://github.com/the-cascade-protocol/runtime"


def a_runtime(directory):
    named = {"vocabulary": {"repository": "https://github.com/the-cascade-protocol/spec"}, "adapters": []}
    (directory / "cascade-runtime.json").write_text(json.dumps(named), encoding="utf-8")
    return directory


def refused(directory, **document):
    return "\n".join(problems(directory, {"@context": CONTEXT_IRI, **document}))


class TestWhatARepositorysCompatibilityJsonMaySay:
    """What a repository's compatibility.json may say · compatibility.json, vocab/compatibility.context.jsonld

    A runtime commits a `compatibility.json` naming its hosts, and a repository a runtime reads may commit one naming
    the runtimes it must pass with. A file of no known form is refused before anything runs.
    """

    class TestGivenARepositoryWithNoCompatibilityJson:
        """given a repository with no `compatibility.json`"""

        def test_fails_the_compatibility_check_saying_so(self, world):
            """fails the compatibility check, saying so"""
            said = world.tool(world.clone("adapter"), 1)
            assert "holds no compatibility.json" in said

    class TestGivenAFileWithAnotherContext:
        def test_is_refused(self, tmp_path):
            assert "its @context is" in "\n".join(problems(tmp_path, {"mustPassWith": [RUNTIME]}))

    class TestGivenARuntimesFile:
        """given a runtime's file"""

        @pytest.mark.parametrize(
            "document, says",
            [
                pytest.param(
                    {"host": [a_host(command=None)]}, "carries setup and command", id="a host with no command"
                ),
                pytest.param({"host": []}, "names at least one host", id="no host"),
                pytest.param(
                    {"host": [a_host(release={})]}, "release is not a key a host carries", id="a key no host has"
                ),
                pytest.param(
                    {"host": [a_host()], "mustPassWith": [RUNTIME]}, "names no mustPassWith", id="counterparts"
                ),
            ],
        )
        def test_is_refused(self, tmp_path, document, says):
            assert says in refused(a_runtime(tmp_path), **document)

        def test_is_accepted_with_a_host_carrying_setup_and_command(self, tmp_path):
            assert refused(a_runtime(tmp_path), host=[a_host()]) == ""

    class TestGivenTheFileOfARepositoryARuntimeReads:
        """given the file of a repository a runtime reads"""

        @pytest.mark.parametrize(
            "document, says",
            [
                pytest.param({}, "names a runtime in mustPassWith", id="no runtime"),
                pytest.param({"mustPassWith": RUNTIME}, "written as a JSON array", id="entries not a list"),
                pytest.param({"mustPassWith": [RUNTIME], "host": [a_host()]}, "carries no host", id="a host"),
                pytest.param(
                    {"mustPassWith": ["https://github.com/the-cascade-protocol/cascade-bridge-spec"]},
                    "No repository in mustPassWith is named cascade-bridge-spec",
                    id="a counterpart named cascade-bridge-spec",
                ),
            ],
        )
        def test_is_refused(self, tmp_path, document, says):
            assert says in refused(tmp_path, **document)

        def test_is_accepted_naming_a_runtime(self, tmp_path):
            assert refused(tmp_path, mustPassWith=[RUNTIME]) == ""
