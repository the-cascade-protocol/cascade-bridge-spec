"""What a caller's workflow starts: it fetches a version, and the checks run from the one picked."""


class TestRunningTheChecksFromTheVersionARunPicked:
    """Running the checks from the version a run picked · scripts/compatibility.py

    A caller fetches the default branch's tooling, which picks a version of the specification and hands the run to it.
    Picking happens before anything is installed.
    """

    class TestGivenAVersionPicked:
        def test_runs_the_checks_not_the_version_fetched_to_start(self, world):
            """runs the checks, not the version fetched to start"""
            runtime, event = world.runtime_under_test()

            said = world.tool(runtime, in_a_process=True, **world.ci(event=event))

            assert "the checks run from" in said
            assert str(world.workspace / "cascade-bridge-spec") in said
            assert said.count("compatibility: ") == 1
