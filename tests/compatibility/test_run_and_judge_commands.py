"""A runtime on each of its hosts, judged by its EARL report."""

import sys

import pytest

from compatibility_world import a_host, write_compatibility


class TestRunningARuntimeOnEveryHostItNames:
    """Running a runtime on every host it names · host

    A host is one way a runtime is set up and run. Its conformance command is run and judged on every host, and one
    host on which its report does not hold fails the run.
    """

    class TestGivenARuntimeWhoseReportHolds:
        def test_holds(self, world):
            said = world.tool(world.runtime_beside_what_it_names())
            assert "holds; 2 passed" in said
            assert "does not hold" not in said
            assert "the runtime on 1 host: 1 hold, 0 do not" in said
            assert "a result produced from uncommitted edits is feedback, never evidence" not in said

    class TestGivenARuntimeWhoseReportDoesNotHold:
        @pytest.mark.parametrize(
            "canned, says",
            [
                pytest.param("none", ["does not hold; it wrote no report"], id="a run that wrote no report"),
                pytest.param(
                    "failed",
                    ["rule-2 is reported failed: a report that holds gives only passed, cantTell or untested"],
                    id="a test reported failed",
                ),
            ],
        )
        def test_does_not_hold_saying_what_its_report_says(self, world, canned, says):
            """does not hold, saying what its report says"""
            said = world.tool(world.runtime_beside_what_it_names(canned), 1)
            for fragment in says:
                assert fragment in said

    class TestGivenARuntimeWhoseSetupFailed:
        """given a runtime whose setup failed"""

        def test_says_so_rather_than_that_it_wrote_no_report(self, world):
            runtime = world.runtime_beside_what_it_names(setup=[sys.executable, "-c", "raise SystemExit(1)"])
            said = world.tool(runtime, 1)
            assert "does not hold; it was not run" in said
            assert "it wrote no report" not in said

    class TestGivenARuntimeNamingTwoHosts:
        def test_is_run_and_judged_on_each(self, world):
            runtime = world.runtime_beside_what_it_names()
            write_compatibility(runtime, {"host": [a_host("node"), a_host("browser", canned="failed")]})
            said = world.tool(runtime, 1)
            assert "the runtime on 2 hosts: 1 hold, 1 do not" in said
