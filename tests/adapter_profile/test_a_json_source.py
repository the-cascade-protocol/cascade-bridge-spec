from rdflib import Literal, URIRef

import queries
from _terms import BRIDGE
from adapter_profile_world import envelope_named, shape_file_messages


class TestDeclaringAJSONSourceFormat:
    """Declaring a JSON source format · bridge:recordPath, bridge:rootMember

    A JSON source has no element names, so its adapter says where the records are with a JSONPath, in a subset a Bridge
    reads without a JSONPath library.
    """

    class TestGivenACrateThatDeclaresItRightly:
        def test_reports_nothing_for_a_record_path_written_with_brackets(self, json_crate):
            json_crate.graph.set(
                (envelope_named(json_crate, "set"), BRIDGE.jsonPathOfEachRecord, Literal("$['records'][*]"))
            )
            assert not shape_file_messages(json_crate, "envelope.ttl")

    class TestGivenACrateThatDeclaresItWrongly:
        def test_reports_a_source_media_type_no_lift_applies_to(self, json_crate):
            json_crate.graph.set((json_crate.root, BRIDGE.sourceMediaType, Literal("text/csv")))
            assert "is one a lift applies to" in shape_file_messages(json_crate, "adapter.ttl")

        def test_reports_a_json_adapter_naming_an_element_name_of_each_record(self, json_crate):
            json_crate.graph.add((json_crate.root, BRIDGE.elementNameOfEachRecord, Literal("ExampleRecord")))
            assert "An adapter whose bridge:sourceMediaType is JSON carries no bridge:elementNameOfEachRecord" in (
                shape_file_messages(json_crate, "adapter.ttl")
            )

        def test_reports_an_xml_adapter_naming_no_element_name_of_each_record(self, crate):
            crate.graph.remove((crate.root, BRIDGE.elementNameOfEachRecord, None))
            assert "An adapter whose bridge:sourceMediaType is XML carries a bridge:elementNameOfEachRecord" in (
                shape_file_messages(crate, "adapter.ttl")
            )

        def test_reports_a_json_envelope_naming_no_record_path(self, json_crate):
            json_crate.graph.remove((envelope_named(json_crate, "set"), BRIDGE.jsonPathOfEachRecord, None))
            assert "carries a bridge:docRootMemberName and a bridge:jsonPathOfEachRecord" in shape_file_messages(
                json_crate, "envelope.ttl"
            )

        def test_reports_a_record_path_outside_the_subset(self, json_crate):
            json_crate.graph.set(
                (envelope_named(json_crate, "set"), BRIDGE.jsonPathOfEachRecord, Literal("$..records"))
            )
            assert "written in the subset of RFC 9535 JSONPath" in shape_file_messages(json_crate, "envelope.ttl")


class TestFindingsQueriesOfAJSONSource:
    """Findings queries of a JSON source · adapter/profile/must/queries.py

    A finding about a JSON document selects by JSON Pointer.
    """

    class TestGivenAFindingsQueryOfAJSONSource:
        """given a findings query of a JSON source"""

        def test_reports_a_json_findings_query_constructing_an_xpath_selector(self, json_package):
            json_package.edit(
                "in/example-findings.rq",
                """a oa:FragmentSelector ;
        dcterms:conformsTo <https://www.rfc-editor.org/rfc/rfc6901> ;""",
                "a oa:XPathSelector ;",
            )
            assert "where a finding about a JSON document selects by oa:FragmentSelector" in "\n".join(
                queries.malformed(json_package.crate)
            )

        def test_reports_a_json_findings_query_whose_pointer_does_not_conform_to_rfc_6901(self, json_package):
            json_package.edit(
                "in/example-findings.rq",
                """a oa:FragmentSelector ;
        dcterms:conformsTo <https://www.rfc-editor.org/rfc/rfc6901> ;""",
                "a oa:FragmentSelector ;",
            )
            assert "whose dcterms:conformsTo is not <https://www.rfc-editor.org/rfc/rfc6901>" in "\n".join(
                queries.malformed(json_package.crate)
            )

    class TestGivenAnEnvelopeNamingASourceSchemaOfItsOwn:
        def test_reports_an_envelope_source_schema_naming_no_file_of_the_crate(self, json_crate):
            listing = envelope_named(json_crate, "listing")
            schema = json_crate.graph.value(listing, BRIDGE.sourceSchema)
            json_crate.graph.set((listing, BRIDGE.sourceSchema, URIRef(str(schema).replace("listing", "absent"))))
            assert "names a crate File entity" in shape_file_messages(json_crate, "envelope.ttl")

        def test_reports_nothing_for_an_adapters_source_schema_naming_a_subschema_of_a_crate_file(self, json_crate):
            listing = envelope_named(json_crate, "listing")
            json_crate.graph.set(
                (json_crate.root, BRIDGE.sourceSchema, json_crate.graph.value(listing, BRIDGE.sourceSchema))
            )
            assert not shape_file_messages(json_crate, "adapter.ttl")
