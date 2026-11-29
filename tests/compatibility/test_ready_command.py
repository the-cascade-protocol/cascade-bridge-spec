"""The merge gate: a pull request merges only after the pull requests it names have merged."""

import pytest

from compatibility_tool import ready
from compatibility_world import depends_on

GATE = "ready-to-merge"
PULL_7 = "https://github.com/the-cascade-protocol/adapter/pull/7"


@pytest.fixture(autouse=True)
def no_time_passes_but_what_the_gate_sleeps(monkeypatch):
    now = [0]
    monkeypatch.setattr(ready, "monotonic", lambda: now[0])
    monkeypatch.setattr(ready, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))


def adapter_naming_the_engine_back(world, *runs, merged=False):
    state = "closed" if merged else "open"
    head = world.pull_request("adapter", 7, body=depends_on("engine", 1), state=state, merged=merged)
    for name, status, conclusion in runs:
        world.pull_requests.check_run("adapter", head, name, status=status, conclusion=conclusion)
    return world.engine_under_test(body=depends_on("adapter", 7))


class TestTheMergeGate:
    """The merge gate · --check ready-to-merge

    A pull request merges only once every pull request it names has merged, or names it back and has passed every check
    but its own gate.
    """

    class TestGivenTheReadyToMergeCheckIsAskedFor:
        """given the ready-to-merge check is asked for"""

        def test_fails_while_a_named_pull_request_is_open_naming_it(self, world):
            """fails while a named pull request is open, naming it"""
            head = world.pull_request("adapter", 7)
            world.pull_requests.check_run("adapter", head, "compatibility")
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            said = world.tool(engine, 1, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "adapter/pull/7" in said
            assert "has not merged" in said

        def test_passes_once_the_named_pull_request_has_merged(self, world):
            world.pull_request("adapter", 7, state="closed", merged=True)
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event))

            assert "adapter/pull/7" in said
            assert "has merged" in said

        def test_tells_a_pull_request_closed_without_merging_to_cut_the_line_naming_it(self, world):
            world.pull_request("adapter", 7, state="closed")
            world.pull_request("adapter", 8)
            engine, event = world.engine_under_test(body=depends_on("adapter", 7) + depends_on("adapter", 8))

            said = world.tool(engine, 1, check="ready-to-merge", **world.ci(event=event))

            assert "adapter/pull/7 is closed without merging: cut the Depends-On: line naming it" in said
            assert "adapter/pull/8 has not merged" in said

        @pytest.mark.parametrize("status", [404, 403], ids=["not found", "forbidden"])
        def test_passes_with_a_warning_for_a_named_pull_request_it_cannot_see(self, world, status):
            world.pull_requests.refuse("private", 123, status)
            engine, event = world.engine_under_test(body=depends_on("private", 123))

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event))

            assert "private/pull/123 could not be read" in said
            assert "not checked" in said
            assert "FAIL" not in said

        def test_fails_an_unknown_pull_request_number_in_a_repository_it_can_read(self, world):
            world.pull_request("adapter", 8)
            engine, event = world.engine_under_test(body=depends_on("adapter", 99))

            said = world.tool(engine, 1, check="ready-to-merge", **world.ci(event=event))

            assert "adapter/pull/99 could not be read: 404" in said

        def test_fails_a_named_pull_request_whose_read_failed_for_any_other_reason(self, world):
            world.pull_requests.refuse("private", 123, 500)
            engine, event = world.engine_under_test(body=depends_on("private", 123))

            said = world.tool(engine, 1, check="ready-to-merge", **world.ci(event=event))

            assert "private/pull/123 could not be read: 500" in said

        def test_passes_a_pull_request_naming_nothing(self, world):
            engine, event = world.engine_under_test()

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event))

            assert "names no pull request" in said

    class TestGivenACycleOfPullRequestsNamingEachOther:
        def test_passes_a_cycle_member_whose_checks_succeeded_apart_from_its_own_gate(self, world):
            engine, event = adapter_naming_the_engine_back(
                world,
                ("compatibility", "completed", "success"),
                ("ruff and pytest", "completed", "success"),
                (GATE, "in_progress", None),
            )

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "adapter/pull/7" in said

        def test_fails_a_member_naming_its_failed_check_without_waiting_for_the_rest(self, world):
            """fails a member naming its failed check, without waiting for the rest"""
            engine, event = adapter_naming_the_engine_back(
                world,
                ("compatibility", "in_progress", None),
                ("the adapter's own tests", "completed", "failure"),
                (GATE, "in_progress", None),
            )

            said = world.tool(engine, 1, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "its the adapter's own tests has not succeeded: failure" in said
            assert "waiting" not in said

        def test_waits_for_a_cycle_member_whose_check_is_still_running(self, world, monkeypatch):
            engine, event = adapter_naming_the_engine_back(world, ("compatibility", "in_progress", None))
            [running] = world.pull_requests.check_runs_by_commit[
                ("adapter", world.pull_requests.get("adapter", 7)["head"]["sha"])
            ]
            monkeypatch.setattr(
                ready, "sleep", lambda seconds: running.update(status="completed", conclusion="success")
            )

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "waiting" in said
            assert "adapter/pull/7 names this pull request back, and its checks have succeeded" in said

        def test_takes_the_latest_run_of_a_cycle_members_check(self, world):
            """takes the latest run of a cycle member's check"""
            engine, event = adapter_naming_the_engine_back(
                world, ("compatibility", "completed", "failure"), ("compatibility", "completed", "success")
            )

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "adapter/pull/7 names this pull request back, and its checks have succeeded" in said

        def test_counts_a_pull_request_naming_it_back_through_another_as_a_cycle_member(self, world):
            head = world.pull_request("adapter", 7, body=depends_on("cascade-bridge-spec", 3))
            world.pull_requests.check_run("adapter", head, "compatibility")
            spec = world.pull_request("cascade-bridge-spec", 3, body=depends_on("engine", 1))
            world.pull_requests.check_run("cascade-bridge-spec", spec, "ruff and pytest")
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "adapter/pull/7" in said

        def test_discounts_the_gate_by_its_check_name_not_its_job_id(self, world):
            """discounts the gate by its check name, not its job id"""
            gate = "checks / Ready to merge"
            engine, event = adapter_naming_the_engine_back(
                world, ("compatibility", "completed", "success"), (gate, "in_progress", None)
            )

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event, gate=gate))

            assert "adapter/pull/7" in said

        def test_fails_a_cycle_whose_member_names_a_pull_request_outside_it(self, world):
            world.pull_request("cascade-bridge-spec", 3)
            head = world.pull_request("adapter", 7, body=depends_on("engine", 1) + depends_on("cascade-bridge-spec", 3))
            world.pull_requests.check_run("adapter", head, "compatibility")
            engine, event = world.engine_under_test(body=depends_on("adapter", 7))

            said = world.tool(engine, 1, check="ready-to-merge", **world.ci(event=event, gate=GATE))

            assert "cascade-bridge-spec/pull/3" in said

    class TestGivenThePullRequestUnderTest:
        """given the pull request under test"""

        def test_a_description_with_no_breaking_section_is_not_refused(self, world):
            engine, event = world.engine_under_test()

            said = world.tool(engine, check="ready-to-merge", **world.ci(event=event))

            assert "FAIL" not in said
