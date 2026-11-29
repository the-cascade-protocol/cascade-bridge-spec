"""What a caller's workflow starts: it fetches a version, and the checks run from the one picked."""


class TestRunningTheChecksFromTheVersionARunPicked:
    """Running the checks from the version a run picked · scripts/compatibility.py

    A caller fetches the default branch's tooling, which picks a version of the specification and hands the run to it.
    Picking happens before anything is installed.
    """

    class TestGivenARepositoryWithNothingToCheck:
        def test_is_not_reported_as_a_pass(self, world):
            adapter = world.clone("adapter")
            world.pull_request("adapter", 1)

            said = world.tool(adapter, **world.ci(repository="adapter", event=world.event(1, "adapter")))

            assert "nothing to check" in said
            assert "\nPASS\n" not in said

    class TestGivenAVersionPicked:
        def test_runs_the_checks_not_the_version_fetched_to_start(self, world):
            """runs the checks, not the version fetched to start"""
            engine, event = world.engine_under_test()

            said = world.tool(engine, in_a_process=True, **world.ci(event=event))

            assert "the checks run from" in said
            assert str(world.workspace / "cascade-bridge-spec") in said
            assert said.count("compatibility: ") == 1
