"""A runtime: handed the repositories cascade-runtime.json names, each picked as a counterpart is, and judged by its report."""

import json
from pathlib import Path

from compatibility_world import ADAPTER_URL, VOCABULARY, VOCABULARY_URL, depends_on, git, write_compatibility

HANDED = "fake runtime: folder "


def handed(said):
    return dict(
        (repository, Path(folder))
        for repository, _, folder in (
            line.split(HANDED, 1)[1].strip().partition(" ") for line in said.splitlines() if HANDED in line
        )
    )


def under_test_beside_the_runtime(world, name):
    """A repository the runtime reads, naming it in `mustPassWith`, with the runtime and what else it names beside."""
    under_test = world.clone(name)
    write_compatibility(under_test, {"mustPassWith": [world.url("runtime")]})
    world.clone("adapter" if name == VOCABULARY else VOCABULARY)
    world.offline()
    return under_test, world.runtime()


class TestRunningARuntimeOnTheRepositoriesItNames:
    """Running a runtime on the repositories it names · cascade-runtime.json, --folder, --checkout-only

    A runtime names its vocabulary and adapters in `cascade-runtime.json`. A run picks each, hands it to the runtime's
    conformance command by folder, and judges the report the command writes.
    """

    class TestGivenARuntimeWhoseReportHolds:
        def test_is_handed_each_repository_it_names_at_the_head_of_its_default_branch(self, world):
            """is handed each repository it names, at the head of its default branch"""
            runtime, event = world.runtime_under_test()

            said = world.tool(runtime, **world.ci(event=event))

            folders = handed(said)
            assert git("rev-parse", "HEAD", cwd=folders[VOCABULARY_URL]) == world.commits[VOCABULARY]
            assert git("rev-parse", "HEAD", cwd=folders[ADAPTER_URL]) == world.commits["adapter"]
            assert "the runtime on 1 host: 1 hold, 0 do not" in said
            assert "fake runtime: pull requests " in said

    class TestGivenARuntimeAskedOnlyToCheckOut:
        def test_places_what_it_names_and_runs_nothing(self, world):
            runtime, event = world.runtime_under_test(body=depends_on("adapter", 7))
            world.pull_request("adapter", 7)

            said = world.tool(runtime, checkout_only=True, **world.ci(event=event))

            assert HANDED not in said
            assert world.record()["repositories"]["adapter"]["how"] == "pull request #7 merged into main"
            assert not (world.results / "table.md").exists()

    class TestGivenARepositoryUnderTestThatNamesARuntime:
        """given a repository under test that names a runtime in `mustPassWith`"""

        def test_is_handed_in_for_the_adapter_of_its_name_with_the_vocabulary_the_runtime_names(self, world):
            """is handed in for the adapter of its name, with the vocabulary the runtime names"""
            adapter, _ = under_test_beside_the_runtime(world, "adapter")

            said = world.tool(adapter)

            folders = handed(said)
            assert folders[ADAPTER_URL] == adapter
            assert folders[VOCABULARY_URL] == adapter.parent / VOCABULARY
            assert "the runtime on 1 host: 1 hold, 0 do not" in said

        def test_is_handed_in_for_the_vocabulary_of_its_name_with_the_adapters_the_runtime_names(self, world):
            """is handed in for the vocabulary of its name, with the adapters the runtime names"""
            vocabulary, _ = under_test_beside_the_runtime(world, VOCABULARY)

            said = world.tool(vocabulary)

            folders = handed(said)
            assert folders[VOCABULARY_URL] == vocabulary
            assert folders[ADAPTER_URL] == vocabulary.parent / "adapter"

        def test_is_run_in_ci_with_the_runtime_at_the_head_of_its_default_branch(self, world):
            """is run in CI with the runtime at the head of its default branch"""
            world.runtime_origin()
            world.pull_request(VOCABULARY, 1)
            vocabulary = world.clone(VOCABULARY)
            write_compatibility(vocabulary, {"mustPassWith": [world.url("runtime")]})

            said = world.tool(
                vocabulary, **world.ci(repository=VOCABULARY, event=world.event(1, repository=VOCABULARY))
            )

            folders = handed(said)
            assert folders[VOCABULARY_URL] == vocabulary
            assert folders[ADAPTER_URL] == world.workspace / "adapter"
            assert "the runtime on 1 host: 1 hold, 0 do not" in said

    class TestGivenARepositoryUnderTestThatItsRuntimeDoesNotName:
        """given a repository under test that the runtime it names in `mustPassWith` does not name"""

        def test_fails_rather_than_run_the_runtime_without_it(self, world):
            """fails rather than run the runtime without the repository under test"""
            adapter, runtime = under_test_beside_the_runtime(world, "adapter")
            (runtime / "cascade-runtime.json").write_text(
                json.dumps({"vocabulary": {"repository": VOCABULARY_URL}, "adapters": []}) + "\n", encoding="utf-8"
            )
            git("commit", "-q", "-am", "runtime: names no adapter", cwd=runtime)

            said = world.tool(adapter, 1)

            assert "does not name" in said
            assert HANDED not in said

    class TestGivenARepositoryNamedInMustPassWithThatIsNoRuntime:
        """given a repository named in `mustPassWith` that is no runtime"""

        def test_is_refused(self, world):
            vocabulary = world.clone(VOCABULARY)
            write_compatibility(vocabulary, {"mustPassWith": [world.url("adapter")]})
            world.clone("adapter")

            said = world.tool(vocabulary, 1)

            assert "holds no cascade-runtime.json" in said
