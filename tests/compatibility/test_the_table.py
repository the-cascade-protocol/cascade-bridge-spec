"""What a run records: a row per repository it used, on the summary page and in the results."""


class TestTheTableARunWrites:
    """The table a run writes · table.md

    The table is what a person reads on the pull request: one row per repository the run used, the version picked and
    how, and for a counterpart whether it holds.
    """

    class TestGivenARun:
        def test_has_a_row_for_each_repository_used_of_which_only_a_counterparts_says_whether_it_holds(self, world):
            """has a row for each repository used, of which only a counterpart's says whether it holds"""
            engine, event = world.engine_under_test()

            world.tool(engine, **world.ci(event=event))

            rows = {
                name: " | ".join(world.table_row(name).values())
                for name in ("engine", "cascade-bridge-spec", "adapter")
            }
            assert all(rows.values()), world.table()
            assert "pull request #1 merged into main" in rows["engine"]
            assert "holds" in rows["adapter"]
            assert "holds" not in rows["engine"]
            assert "holds" not in rows["cascade-bridge-spec"]
            assert "[adapter]" in world.table_in_results()
