"""Which version of the vocabulary repository an adapter names a run reads its vocabularies at, and what it does with it."""

from pathlib import Path

from compatibility_world import (
    VOCABULARY,
    VOCABULARY_FILES,
    VOCABULARY_OWNER,
    VOCABULARY_PATH,
    depends_on,
    git,
)

GIVEN = "fake engine: vocabularies "


def row(world):
    return world.record()["repositories"].get(VOCABULARY, {})


def table_row(world):
    return " | ".join(world.table_row(VOCABULARY).values())


def given_to_the_engine(said):
    assert GIVEN in said, said
    return Path(said.split(GIVEN, 1)[1].splitlines()[0].strip())


class TestPickingTheCascadeVocabularyAnAdapterNames:
    """Picking the Cascade vocabulary an adapter names · bridge:cascadeVocabularyRepository

    An adapter names the vocabulary repository it reads and the files it reads there. A run picks that repository as it
    picks a counterpart and gives it to the engine.
    """

    class TestGivenAnAdapterNamingAVocabularyRepository:
        def test_has_it_given_to_the_engine_at_the_head_of_its_default_branch(self, world):
            engine, event = world.engine_under_test()

            said = world.tool(engine, **world.ci(event=event))

            given = given_to_the_engine(said)
            assert git("rev-parse", "HEAD", cwd=given) == world.commits[VOCABULARY]
            assert (given / VOCABULARY_FILES[0]).is_file()
            assert row(world).get("commit") == world.commits[VOCABULARY]
            assert world.commits[VOCABULARY][:7] in table_row(world)

    class TestGivenAVocabularyPullRequestClosedWithoutMerging:
        def test_fails_the_check_naming_it(self, world):
            """fails the check, naming it"""
            world.pull_request(VOCABULARY, 5, state="closed")
            engine, event = world.engine_under_test(body=depends_on(VOCABULARY, 5, owner=VOCABULARY_OWNER))

            said = world.tool(engine, 1, **world.ci(event=event))

            assert f"{VOCABULARY_PATH}/pull/5" in said
            assert "closed without merging" in said
