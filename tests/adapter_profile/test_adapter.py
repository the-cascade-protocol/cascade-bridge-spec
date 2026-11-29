from _terms import BRIDGE
from adapter_profile_world import shape_file_messages


class TestWhatAnAdaptersCrateNames:
    """What an adapter's crate names · adapter/profile/must/adapter.ttl

    The crate's root entity is the adapter: it names its format id, its mappings, the vocabulary files it reads and,
    where it has them, its gap scheme and list of carried fields. A failing run prints the sentence of the shape that was
    broken.
    """

    class TestGivenACrateThatLacksOrMisstatesOneThing:
        def test_reports_a_crate_that_names_no_vocabulary_file(self, crate):
            crate.graph.remove((crate.root, BRIDGE.vocabularyFile, None))
            assert "bridge:vocabularyFile" in shape_file_messages(crate, "adapter.ttl")
