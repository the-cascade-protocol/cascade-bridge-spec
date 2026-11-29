"""A local run uses every sibling as it is on disk, fetching nothing."""

from compatibility_world import git


class TestRunningOnADevelopersMachine:
    """Running on a developer's machine · python3 scripts/compatibility.py <dir>

    A local run reads no pull request: it uses every sibling checkout as it is on disk, uncommitted edits included.
    """

    class TestGivenASiblingOnAnotherBranchWithUncommittedEdits:
        def test_is_used_as_it_is(self, world):
            engine = world.engine_beside_adapter()
            adapter = world.workspace / "adapter"
            git("checkout", "-q", "-b", "feat/next", cwd=adapter)
            (adapter / "README.md").write_text("an uncommitted edit\n", encoding="utf-8")

            said = world.tool(engine)

            assert "feat/next" in said
            assert "uncommitted edits): holds" in said
            assert "a result produced from uncommitted edits is feedback, never evidence" in said
            assert git("symbolic-ref", "--short", "HEAD", cwd=adapter) == "feat/next"
            assert world.record()["repositories"]["adapter"]["how"] == "the sibling's working tree, on feat/next"

    class TestGivenAMissingSibling:
        def test_stops_with_the_git_clone_command_for_it(self, world):
            """stops with the `git clone` command for it"""
            said = world.tool(world.engine([world.url("adapter")]), 1)

            assert f"clone it with: git clone {world.url('adapter')}" in said
            assert "Traceback" not in said
