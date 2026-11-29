"""What a run records: a row per repository it used, on the summary page and in the results."""

from compatibility_world import git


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

    class TestGivenACounterpartWhoseCrateWouldNotValidate:
        def test_is_run_and_judged(self, world):
            """is run and judged

            Rule: a counterpart's files are read for what running it needs, never validated.
            """
            crate = world.origin("adapter") / "ro-crate-metadata.json"
            crate.write_text(
                crate.read_text(encoding="utf-8").replace('"@id": "./"', '"bridge:mappings": "old", "@id": "./"')
            )
            git("commit", "-qam", "a crate the profile would refuse", cwd=world.origin("adapter"))
            engine, event = world.engine_under_test()

            said = world.tool(engine, **world.ci(event=event))

            assert "holds" in said
            assert "does not hold" not in said
