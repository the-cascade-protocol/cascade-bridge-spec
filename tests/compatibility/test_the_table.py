"""What a run records: a row per repository it used, on the summary page and in the results."""

from compatibility_world import VOCABULARY


class TestTheTableARunWrites:
    """The table a run writes · table.md

    The table is what a person reads on the pull request: one row per repository the run used, the version picked and
    how, and for a runtime on a host whether its report holds.
    """

    class TestGivenARun:
        def test_has_a_row_for_each_repository_used_of_which_only_a_runtime_on_a_host_says_whether_it_holds(
            self, world
        ):
            """has a row for each repository used, of which only a runtime's on a host says whether it holds"""
            runtime, event = world.runtime_under_test()

            world.tool(runtime, **world.ci(event=event))

            rows = [" | ".join(row.values()) for row in world.table_rows()]
            used = {
                name: [row for row in rows if row.startswith(f"[{name}]")]
                for name in ("runtime", "cascade-bridge-spec", VOCABULARY, "adapter")
            }
            assert all(used.values()), world.table()
            under_test, on_its_host = used["runtime"]
            assert "pull request #1 merged into main" in under_test
            assert "holds" not in under_test
            assert "node" in on_its_host and "holds" in on_its_host
            assert not any(
                "holds" in row for name in ("cascade-bridge-spec", VOCABULARY, "adapter") for row in used[name]
            )
            assert "[adapter]" in world.table_in_results()
