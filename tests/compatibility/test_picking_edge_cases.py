"""What a description can name, and what a run may not let that do to its record."""

from compatibility_world import depends_on, git


def writing(name, text=None):
    return lambda path: (path / name).write_text(f"{text or name}\n", encoding="utf-8")


def runtime_checked_out_as_ci_does(world, body):
    """Pull request #1 under test, in a checkout of one commit, as actions/checkout leaves it."""
    world.pull_request("runtime", 1, body=body)
    runtime = world.workspace / "runtime"
    git("clone", "-q", "--depth", "1", world.url("runtime"), str(runtime))
    return runtime, world.event(1)


class TestPullRequestsNamedInTheRepositoryUnderTest:
    """Pull requests named in the repository under test · Depends-On:

    A pull request may name others of its own repository; they are merged into its checkout in the order of their
    numbers, so a set that will land together is tested together.
    """

    class TestGivenAPullRequestNamingOneInItsOwnRepository:
        def test_is_tested_with_it_merged_in(self, world):
            """is tested with it merged in

            The pull request named in the repository under test is merged into the checkout under test, as Zuul does.
            """
            world.runtime_origin()
            head = world.pull_request("runtime", 2, body=depends_on("runtime", 1), fill=writing("TWO"))
            world.commit_on_main("runtime", "MOVED")  # the base the two meet at is below the one commit checked out
            runtime, event = runtime_checked_out_as_ci_does(world, depends_on("runtime", 2))

            world.tool(runtime, **world.ci(event=event))

            assert (runtime / "TWO").is_file()
            git("merge-base", "--is-ancestor", head, "HEAD", cwd=runtime)
            row = world.record()["repositories"]["runtime"]
            assert row["role"] == "under test"
            assert row["how"] == "pull request #1 merged into main, and #2 merged into it"
            assert row["commit"] == git("rev-parse", "HEAD", cwd=runtime)
            assert "not used" not in world.table()

    class TestGivenANamedPullRequestInTheRepositoryUnderTestClosedWithoutMerging:
        def test_fails_the_check_naming_the_line_to_cut(self, world):
            """fails the check, naming the line to cut"""
            world.runtime_origin()
            world.pull_request("runtime", 2, state="closed", fill=writing("TWO"))
            world.pull_request("runtime", 3, body=depends_on("runtime", 2), fill=writing("THREE"))
            runtime, event = runtime_checked_out_as_ci_does(world, depends_on("runtime", 3))

            said = world.tool(runtime, 1, **world.ci(event=event))

            assert (
                "the-cascade-protocol/runtime/pull/2 is closed without merging: cut the Depends-On: line naming it in the-cascade-protocol/runtime/pull/3"
                in said
            )


class TestPullRequestsARunCannotRead:
    """Pull requests a run cannot read · GITHUB_TOKEN

    A named pull request the run cannot read fails the check where the run would have used it, and is passed over where
    it would not. A failure of GitHub's own is said as that.
    """

    class TestGivenAnUnreadablePullRequestInACounterpartRepository:
        def test_fails_the_check(self, world):
            """fails the check

            A typo or a deleted pull request names a version the run cannot have.
            """
            runtime, event = world.runtime_under_test(body=depends_on("adapter", 404))

            said = world.tool(runtime, 1, **world.ci(event=event))

            assert "adapter/pull/404 could not be read" in said
