from rdflib import Literal, URIRef
from rdflib.namespace import RDF

from _terms import BRIDGE, SCHEMA
from adapter_profile_world import shape_file_messages


class TestWhatAnAdaptersCrateNames:
    """What an adapter's crate names · adapter/profile/must/adapter.ttl

    The crate's root entity is the adapter: it names its format id, its mappings, the vocabulary files it reads and,
    where it has them, its gap scheme and list of carried fields. A failing run prints the sentence of the shape that was
    broken.
    """

    class TestGivenACrateThatLacksOrMisstatesOneThing:
        def test_reports_a_crate_that_names_no_mapping(self, crate):
            crate.graph.remove((crate.root, BRIDGE.mapping, None))
            assert "names at least one bridge:mapping" in shape_file_messages(crate, "adapter.ttl")

        def test_reports_a_crate_that_names_no_vocabulary_file(self, crate):
            crate.graph.remove((crate.root, BRIDGE.vocabularyFile, None))
            assert "bridge:vocabularyFile" in shape_file_messages(crate, "adapter.ttl")

        def test_reports_a_crate_whose_gap_scheme_is_no_file_entity_in_it(self, crate):
            crate.graph.remove((crate.graph.value(crate.root, BRIDGE.gapScheme), None, None))
            assert "a crate File entity (schema:MediaObject) by IRI, declared text/turtle" in shape_file_messages(
                crate, "adapter.ttl"
            )

        def test_reports_a_crate_that_names_two_lists_of_carried_fields(self, json_crate):
            second = URIRef(json_crate.root + "vocab/more-carried.txt")
            json_crate.graph.add((second, RDF.type, SCHEMA.MediaObject))
            json_crate.graph.add((second, SCHEMA.encodingFormat, Literal("text/plain")))
            json_crate.graph.add((json_crate.root, BRIDGE.carriedFields, second))
            assert "at most one bridge:carriedFields" in shape_file_messages(json_crate, "adapter.ttl")
