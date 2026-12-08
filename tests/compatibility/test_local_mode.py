"""A local run uses every sibling as it is on disk, fetching nothing."""

from compatibility_world import git


class TestRunningOnADevelopersMachine:
    """Running on a developer's machine · python3 scripts/compatibility.py <dir>

    A local run reads no pull request: it uses every sibling checkout as it is on disk, uncommitted edits included.
    """

    class TestGivenASiblingOnAnotherBranchWithUncommittedEdits:
        def test_is_used_as_it_is(self, world):
            runtime = world.runtime_beside_what_it_names()
            adapter = world.workspace / "adapter"
            git("checkout", "-q", "-b", "feat/next", cwd=adapter)
            (adapter / "README.md").write_text("an uncommitted edit\n", encoding="utf-8")

            said = world.tool(runtime)

            assert "feat/next" in said
            assert "a result produced from uncommitted edits is feedback, never evidence" in said
            assert git("symbolic-ref", "--short", "HEAD", cwd=adapter) == "feat/next"
            row = world.record()["repositories"]["adapter"]
            assert row["how"] == "the sibling's working tree, on feat/next"
            assert row["uncommittedEdits"] is True
