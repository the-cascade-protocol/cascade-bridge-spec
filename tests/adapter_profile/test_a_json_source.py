import queries
from _terms import BRIDGE
from adapter_profile_world import envelope_named, shape_file_messages


class TestDeclaringAJSONSourceFormat:
    """Declaring a JSON source format · bridge:recordPath, bridge:rootMember

    A JSON source has no element names, so its adapter says where the records are with a JSONPath, in a subset a Bridge
    reads without a JSONPath library.
    """

    class TestGivenACrateThatDeclaresItWrongly:
        def test_reports_a_json_envelope_naming_no_record_path(self, json_crate):
            json_crate.graph.remove((envelope_named(json_crate, "set"), BRIDGE.jsonPathOfEachRecord, None))
            assert "carries a bridge:docRootMemberName and a bridge:jsonPathOfEachRecord" in shape_file_messages(
                json_crate, "envelope.ttl"
            )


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
