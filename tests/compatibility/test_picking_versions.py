"""Which version of each repository a run uses, as Zuul checks out a required project."""

import json

from compatibility_tool import github
from compatibility_world import depends_on


class TestPickingTheVersionOfEachRepositoryARunUses:
    """Picking the version of each repository a run uses · Depends-On:

    Nothing pins one repository to a commit of another. A run picks each: the pull requests named on `Depends-On:` lines
    merged into the branch they target, else the branch named like the one the run is on, else the default branch.
    """

    class TestGivenANamedPullRequest:
        def test_is_merged_into_the_branch_it_targets(self, world):
            head = world.pull_request("adapter", 7, fill=lambda path: (path / "NOTICE").write_text("named\n"))
            world.commit_on_main("adapter", "AFTER")
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            world.tool(engine, **world.ci(event=event))

            adapter = world.record()["repositories"]["adapter"]
            assert adapter["how"] == "pull request #7 merged into main"
            assert (world.workspace / "adapter" / "NOTICE").read_text() == "named\n"
            assert adapter["commit"] != head, "the run uses the merge, not the pull request's head"
            assert (world.workspace / "adapter" / "AFTER").exists(), "what the branch gained since is there too"

    class TestGivenAPullRequestNamedByANamedPullRequest:
        def test_is_followed(self, world):
            world.pull_request("cascade-bridge-spec", 3)
            world.pull_request("adapter", 7, body=depends_on("cascade-bridge-spec", 3))
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            world.tool(engine, **world.ci(event=event))

            specification = world.record()["repositories"]["cascade-bridge-spec"]
            assert specification["how"] == "pull request #3 merged into main"

    class TestGivenTwoNamedPullRequestsTargetingDifferentBranches:
        def test_fails_the_check_naming_them(self, world):
            """fails the check, naming them"""
            world.branch("adapter", "stable/x")
            world.pull_request("adapter", 7)
            world.pull_request("adapter", 8, base="stable/x")
            engine, event = world.engine_under_test(body=depends_on("adapter", 7) + depends_on("adapter", 8))

            said = world.tool(engine, 1, **world.ci(event=event))

            assert "adapter/pull/7" in said and "adapter/pull/8" in said
            assert "target one branch" in said

    class TestGivenANamedPullRequestThatConflicts:
        def test_fails_the_check_naming_it(self, world):
            """fails the check, naming it"""
            world.pull_request("adapter", 7, fill=lambda path: (path / "README.md").write_text("seven\n"))
            world.pull_request("adapter", 8, fill=lambda path: (path / "README.md").write_text("eight\n"))
            engine, event = world.engine_under_test(body=depends_on("adapter", 7) + depends_on("adapter", 8))

            said = world.tool(engine, 1, **world.ci(event=event))

            assert "adapter/pull/8" in said
            assert "conflict" in said

    class TestGivenANamedPullRequestClosedWithoutMerging:
        def test_fails_the_check_naming_it(self, world):
            """fails the check, naming it"""
            world.pull_request("adapter", 7, state="closed")
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            said = world.tool(engine, 1, **world.ci(event=event))

            assert "adapter/pull/7" in said
            assert "closed without merging" in said

    class TestGivenARunStartedByHand:
        @staticmethod
        def event_of(monkeypatch, tmp_path, api, branch="feature", ref_type="branch", payload=None):
            event = tmp_path / "event.json"
            event.write_text(json.dumps(payload or {}), encoding="utf-8")
            for name, value in {
                "GITHUB_REPOSITORY": "the-cascade-protocol/engine",
                "GITHUB_REF_NAME": branch,
                "GITHUB_REF_TYPE": ref_type,
                "GITHUB_EVENT_PATH": str(event),
            }.items():
                monkeypatch.setenv(name, value)
            return github.event(api)

        class Listing:
            """What GitHub says of the branch: which pull request has it as its head, and the repository's default."""

            def __init__(self, open_pull=None, default="main"):
                self.open_pull, self.default, self.asked = open_pull, default, []

            def default_branch(self, repository):
                self.asked.append("default branch")
                return self.default

            def open_pull_request_from(self, repository, branch):
                self.asked.append(f"pulls from {branch}")
                return self.open_pull

            def pull_request(self, named):
                return {"base": {"ref": "stable/x"}}
