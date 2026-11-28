import pytest
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, SH

import expected_findings
from _codes import W3C_XML_SCHEMA_RULE_ANCHORS
from _terms import BRIDGE, MF, OA
from adapter_profile_world import (
    FIXTURE,
    PREFIXES_OF_FINDINGS,
    THE_GAP,
    a_finding,
    a_row,
    an_output_validation_finding,
    findings_file,
    named_by_rows,
    rows_file,
    rows_of,
    selected_by,
)

FINDINGS = "fixtures/findings/example-0001.ttl"


A_STRAY_SELECTOR_AND_NO_FINDING = (
    PREFIXES_OF_FINDINGS
    + """
[] a oa:XPathSelector ; rdf:value "/no/such/path[99]" .
"""
)


def a_findings_file(**written):
    return findings_file(a_finding(**{"refined": "Note", **written}))


A_GAP_WHOSE_VALUE_IS_OUTSIDE_A_FIXED_SET = "ex:a-status-outside-the-set-the-vocabulary-fixes"


def said_about(crate):
    return [message for message in expected_findings.faulty(crate) if "example-0001.ttl" in message]


EXAMPLE_0003 = FIXTURE / "fixtures" / "findings" / "example-0003.ttl"


class TestWhereAnExpectedFindingPoints:
    """Where an expected finding points · adapter/profile/must/expected_findings.py

    A finding is a note about one node of one input: a selector picks the record, and a refinement may pick one node
    inside it. Each selector of a test's expected findings is evaluated against the test's input, as a Bridge evaluates
    it.
    """

    class TestGivenTheFindingsFileATestNames:
        def test_reports_nothing_for_findings_that_select_the_node_each_one_is_about(self, crate):
            assert not list(expected_findings.faulty(crate))

        def test_reports_expected_findings_that_are_not_turtle(self, package):
            """reports expected findings that are not Turtle"""
            package.edit(FINDINGS, "@prefix rdf:", "@prefixx rdf:")
            assert "does not parse as Turtle" in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_expected_findings_that_are_not_a_file_in_the_package(self, crate):
            result, _, findings = next(crate.graph.triples((None, BRIDGE.expectedFindings, None)))
            crate.graph.set((result, BRIDGE.expectedFindings, URIRef(f"{findings}.absent")))
            assert "which is not a file in this package" in "\n".join(expected_findings.faulty(crate))

        def test_reports_a_finding_naming_a_source_other_than_the_entrys_input(self, package):
            """reports a finding naming a source other than the entry's input"""
            package.write(FINDINGS, a_findings_file(source="<../in/example-0002.xml>"))
            assert (
                "names example-0002.xml as its oa:hasSource, where the entry's bridge:input is example-0001.xml"
                in "\n".join(expected_findings.faulty(package.crate))
            )

        def test_reports_a_finding_with_no_body(self, package):
            package.write(FINDINGS, a_findings_file(body=None))
            assert "carries exactly one oa:hasBody" in "\n".join(expected_findings.faulty(package.crate))

        def test_takes_an_empty_findings_graph_as_valid_meaning_the_input_produces_no_findings(self, package):
            """takes an empty findings graph as valid, meaning the input produces no findings"""
            package.write(FINDINGS, PREFIXES_OF_FINDINGS)
            assert not list(expected_findings.faulty(package.crate))

        def test_reports_expected_findings_whose_only_finding_mistypes_the_annotation_class(self, package):
            package.write(FINDINGS, a_findings_file().replace("a oa:Annotation", "a oa:Annotaton"))
            assert "carries no oa:Annotation" in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_expected_findings_holding_a_selector_but_no_finding(self, package):
            package.write(FINDINGS, A_STRAY_SELECTOR_AND_NO_FINDING)
            assert "carries no oa:Annotation" in "\n".join(expected_findings.faulty(package.crate))

        def test_evaluates_no_selector_for_an_entry_naming_no_input(self, crate):
            for test in crate.entries:
                crate.graph.remove((crate.graph.value(test, MF.action), BRIDGE.input, None))
            assert not [message for message in expected_findings.faulty(crate) if "selects" in message]

    class TestGivenARecordSelector:
        def test_reports_a_finding_that_selects_nothing(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet/ExampleRecord[3]"))
            assert "selects no node of example-0001.xml" in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_record_selector_that_selects_an_attribute_as_a_node_that_is_not_an_element(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet/ExampleRecord[1]/@Version", refined=None))
            assert (
                "selects a node of example-0001.xml that is not an element, where a record's selector selects the record"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_record_selector_that_selects_a_text_node_as_a_node_that_is_not_an_element(self, package):
            package.write(
                FINDINGS, a_findings_file(record="/ExampleRecordSet/ExampleRecord[1]/Label/text()", refined=None)
            )
            assert (
                "selects a node of example-0001.xml that is not an element, where a record's selector selects the record"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_record_selector_that_selects_an_element_inside_a_record(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet/ExampleRecord[1]/Label", refined=None))
            assert (
                "selects Label of example-0001.xml, where a finding is about the document, selecting its "
                "document element, or about a record, selecting ExampleRecord, the adapter's "
                "bridge:elementNameOfEachRecord"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_holds_a_record_selector_to_no_element_name_when_the_adapter_declares_none(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet/ExampleRecord[1]/Label[1]", refined=None))
            crate = package.crate
            crate.graph.remove((crate.root, BRIDGE.elementNameOfEachRecord, None))
            assert not list(expected_findings.faulty(crate))

        def test_reports_a_selector_that_is_not_an_xpath(self, package):
            """reports a selector that is not an XPath"""
            package.write(FINDINGS, a_findings_file(refined="Note["))
            assert "is not an XPath this lint can evaluate" in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_nothing_for_a_record_selector_that_names_its_record_another_way(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet/*[local-name()='ExampleRecord'][1]"))
            assert not list(expected_findings.faulty(package.crate))

    class TestGivenAFindingRefinedToANodeOfItsRecord:
        def test_reports_a_refined_selector_that_selects_no_node_of_its_record(self, package):
            package.write(FINDINGS, a_findings_file(refined="Absent"))
            assert "selects no node of example-0001.xml" in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_refined_selector_that_selects_more_than_one_node_of_its_record(self, package):
            package.write(FINDINGS, a_findings_file(refined="*"))
            assert "selects 2 nodes of example-0001.xml, where a finding selects exactly one" in "\n".join(
                expected_findings.faulty(package.crate)
            )

        def test_reports_a_refined_selector_that_selects_a_node_of_another_record(self, package):
            package.write(
                FINDINGS,
                a_findings_file(record="/ExampleRecordSet/ExampleRecord[2]", refined="../ExampleRecord[1]/Note"),
            )
            assert (
                "../ExampleRecord[1]/Note selects a node of example-0001.xml outside "
                "/ExampleRecordSet/ExampleRecord[2], where a refinement selects a node of the record"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_refined_selector_that_names_its_own_record_from_the_document_root(self, package):
            package.write(
                FINDINGS,
                a_findings_file(
                    record="/ExampleRecordSet/ExampleRecord[2]", refined="/ExampleRecordSet/ExampleRecord[2]/Note"
                ),
            )
            assert (
                "/ExampleRecordSet/ExampleRecord[2]/Note is an XPath rooted at example-0001.xml, "
                "where a refinement is relative to the record its selector names"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_refined_selector_rooted_at_the_document_behind_leading_whitespace(self, package):
            package.write(
                FINDINGS,
                a_findings_file(
                    record="/ExampleRecordSet/ExampleRecord[2]", refined=" /ExampleRecordSet/ExampleRecord[2]/Note"
                ),
            )
            assert (
                "is an XPath rooted at example-0001.xml, where a refinement is relative to the record its selector names"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_refined_selector_rooted_at_the_document_inside_parentheses(self, package):
            package.write(
                FINDINGS,
                a_findings_file(
                    record="/ExampleRecordSet/ExampleRecord[2]", refined="(/ExampleRecordSet/ExampleRecord[2]/Note)"
                ),
            )
            assert (
                "is an XPath rooted at example-0001.xml, where a refinement is relative to the record its selector names"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_reports_a_refined_selector_rooted_at_the_document_once_though_it_also_leaves_its_record(self, package):
            package.write(
                FINDINGS,
                a_findings_file(
                    record="/ExampleRecordSet/ExampleRecord[2]", refined="/ExampleRecordSet/ExampleRecord[1]/Note"
                ),
            )
            said = list(expected_findings.faulty(package.crate))
            assert len(said) == 1, said
            assert "where a refinement is relative to the record its selector names" in said[0]

        def test_reports_nothing_for_a_refined_selector_that_selects_an_attribute(self, package):
            package.write(FINDINGS, a_findings_file(refined="@Version"))
            assert not list(expected_findings.faulty(package.crate))

    class TestGivenAFindingAboutTheWholeDocument:
        def test_reports_nothing_for_one_selecting_the_document_element(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet", refined=None))
            assert not list(expected_findings.faulty(package.crate))

        def test_reports_nothing_for_a_selector_that_names_the_document_element_another_way(self, package):
            package.write(FINDINGS, a_findings_file(record="/*[local-name()='ExampleRecordSet']", refined=None))
            assert not list(expected_findings.faulty(package.crate))

        def test_reports_nothing_for_a_finding_about_the_document_refined_to_one_element_under_the_document_element(
            self, package
        ):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet", refined="ExampleRecord[1]"))
            assert not said_about(package.crate)

        def test_reports_a_finding_about_the_document_whose_refinement_selects_no_element(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet", refined="Absent"))
            assert said_about(package.crate) == [
                "example-0001: example-0001.ttl: Absent selects no node of example-0001.xml, "
                "where a finding selects exactly one"
            ]

        def test_reports_a_finding_about_the_document_whose_refinement_selects_more_than_one_element(self, package):
            package.write(FINDINGS, a_findings_file(record="/ExampleRecordSet", refined="*"))
            assert said_about(package.crate) == [
                "example-0001: example-0001.ttl: * selects 2 nodes of example-0001.xml, where a finding selects exactly one"
            ]


class TestWhatAnExpectedFindingIsAFindingOf:
    """What an expected finding is a finding of · adapter/profile/must/expected_findings.py, oa:hasBody

    A finding's body says what kind of finding it is: a gap of the adapter's own gap scheme, a rule of W3C XML Schema
    that was broken, a SHACL constraint component, or one of the concepts the specification keeps for a Bridge.
    """

    class TestGivenTheBodyOfAFinding:
        def test_reports_a_finding_whose_body_is_no_gap_of_the_adapters_gap_scheme(self, package):
            """reports a finding whose body is no gap of the adapter's gap scheme"""
            package.write(FINDINGS, a_findings_file(body="ex:a-gap-the-scheme-does-not-hold"))
            assert (
                "https://example.org/synthetic-adapter/v1#a-gap-the-scheme-does-not-hold is not a gap of the adapter's "
                "bridge:gapScheme, the anchor of a validation rule in a W3C XML Schema Recommendation, "
                "bridge:schemaRuleUnnamed, bridge:versionNotKept, or cascade:SourcePathNotAccounted"
            ) in "\n".join(said_about(package.crate))

        def test_reports_nothing_for_a_finding_whose_body_is_the_concept_for_a_schema_failure_w3c_names_no_rule_for(
            self, package
        ):
            """reports nothing for a finding whose body is the concept for a schema failure W3C names no rule for"""
            package.write(FINDINGS, a_findings_file(body="bridge:schemaRuleUnnamed"))
            assert not said_about(package.crate)

        def test_reports_nothing_for_a_finding_whose_body_is_the_concept_for_a_version_the_bridge_did_not_keep(
            self, package
        ):
            package.write(FINDINGS, a_findings_file(body="bridge:versionNotKept"))
            assert not said_about(package.crate)

        def test_reports_a_finding_whose_body_is_the_concept_for_an_address_selecting_other_than_one_node(
            self, package
        ):
            package.write(FINDINGS, a_findings_file(body="bridge:addressNotOneNode"))
            assert (
                "https://ns.cascadeprotocol.org/bridge/v1-draft#addressNotOneNode is not a gap of the adapter's "
                "bridge:gapScheme, the anchor of a validation rule in a W3C XML Schema Recommendation, "
                "bridge:schemaRuleUnnamed, bridge:versionNotKept, or cascade:SourcePathNotAccounted"
            ) in "\n".join(said_about(package.crate))

        def test_reports_the_concept_a_census_carries_only_where_the_adapter_names_no_source_accounting(self, package):
            package.write(FINDINGS, a_findings_file(body="cascade:SourcePathNotAccounted"))
            crate = package.crate
            assert not said_about(crate)

            crate.graph.remove((crate.root, BRIDGE.sourceAccounting, None))
            assert (
                "https://ns.cascadeprotocol.org/cascade#SourcePathNotAccounted is not a gap of the adapter's "
                "bridge:gapScheme, the anchor of a validation rule in a W3C XML Schema Recommendation, "
                "bridge:schemaRuleUnnamed, or bridge:versionNotKept, the adapter naming no bridge:sourceAccounting"
            ) in "\n".join(said_about(crate))

        def test_reports_a_body_that_is_the_anchor_of_no_w3c_xml_schema_rule_listing_every_anchor_a_body_may_take(
            self,
            package,
        ):
            """reports a body that is the anchor of no W3C XML Schema rule, listing every anchor a body may take"""
            package.write(FINDINGS, a_findings_file(body="<https://www.w3.org/TR/xmlschema-1/#cvc-nonesuch>"))
            said = "\n".join(said_about(package.crate))
            assert (
                "https://www.w3.org/TR/xmlschema-1/#cvc-nonesuch is not a gap of the adapter's bridge:gapScheme, "
                "the anchor of a validation rule in a W3C XML Schema Recommendation, bridge:schemaRuleUnnamed, "
                "bridge:versionNotKept, or cascade:SourcePathNotAccounted"
            ) in said
            assert [str(anchor) for anchor in W3C_XML_SCHEMA_RULE_ANCHORS if str(anchor) not in said] == []

        def test_reports_a_finding_whose_body_names_a_rule_in_the_recommendation_that_does_not_define_it(self, package):
            package.write(FINDINGS, a_findings_file(body="<https://www.w3.org/TR/xmlschema-1/#cvc-pattern-valid>"))
            assert (
                "https://www.w3.org/TR/xmlschema-1/#cvc-pattern-valid is not a gap of the adapter's bridge:gapScheme, "
                "the anchor of a validation rule in a W3C XML Schema Recommendation, bridge:schemaRuleUnnamed, "
                "bridge:versionNotKept, or cascade:SourcePathNotAccounted"
            ) in "\n".join(said_about(package.crate))

        def test_reports_nothing_for_a_finding_whose_gap_is_a_value_outside_a_fixed_set_carrying_no_source_value(
            self, package
        ):
            package.write(FINDINGS, a_findings_file(body=A_GAP_WHOSE_VALUE_IS_OUTSIDE_A_FIXED_SET))
            assert not said_about(package.crate)

        def test_reports_nothing_for_a_finding_carrying_the_source_value_that_made_it_fire_where_its_gap_is_of_another_kind(
            self,
            package,
        ):
            package.write(FINDINGS, a_findings_file(value='"a free-text note"'))
            assert not said_about(package.crate)

        def test_reports_nothing_for_a_finding_whose_gap_is_a_value_outside_a_fixed_set_carrying_that_value(
            self, package
        ):
            package.write(
                FINDINGS, a_findings_file(body=A_GAP_WHOSE_VALUE_IS_OUTSIDE_A_FIXED_SET, value='"provisional"')
            )
            assert not said_about(package.crate)

        def test_reports_nothing_for_a_finding_whose_body_is_the_shacl_constraint_component_that_failed(self, package):
            """reports nothing for a finding whose body is the SHACL constraint component that failed"""
            package.write(FINDINGS, findings_file(an_output_validation_finding(body="sh:MinCountConstraintComponent")))
            assert not said_about(package.crate)

        def test_reports_nothing_for_a_finding_whose_body_is_the_gap_a_predicate_no_ontology_declares_opens(
            self, package
        ):
            package.write(FINDINGS, findings_file(an_output_validation_finding(body="bridge:predicateNotDeclared")))
            assert not said_about(package.crate)

        def test_reports_a_finding_whose_body_is_the_name_of_no_shacl_constraint_component(self, package):
            """reports a finding whose body is the name of no SHACL constraint component"""
            package.write(FINDINGS, findings_file(an_output_validation_finding(body="sh:NonesuchConstraintComponent")))
            assert "http://www.w3.org/ns/shacl#NonesuchConstraintComponent is not a gap of the adapter's" in "\n".join(
                said_about(package.crate)
            )

    class TestGivenTheSchemaFindingsOfExample0003:
        """given the schema findings of `example-0003`"""

        def test_classes_each_as_a_w3c_xml_schema_rule_at_the_one_element_both_were_broken_on(self):
            """classes each as a W3C XML Schema rule, at the one element both were broken on"""
            committed = Graph().parse(EXAMPLE_0003, format="turtle")
            findings = [
                finding
                for finding in committed.subjects(RDF.type, OA.Annotation)
                if committed.value(finding, SH.resultSeverity) == SH.Violation
            ]
            bodies = {committed.value(finding, OA.hasBody) for finding in findings}
            assert len(set(committed.subjects(RDF.type, OA.Annotation))) == len(findings) == 2, (
                "the vector has two findings, both schema violations"
            )
            assert len(bodies) == 2, "the two findings have two different bodies"
            assert bodies <= W3C_XML_SCHEMA_RULE_ANCHORS
            assert len({selected_by(committed, finding) for finding in findings}) == 1, "both select the same node"


THE_ROW_SAYS_WHAT_THE_FINDING_DOES = {
    "a record that selects nothing": {"record": "/ExampleRecordSet/ExampleRecord[3]"},
    "a record selector that selects an attribute": {
        "record": "/ExampleRecordSet/ExampleRecord[1]/@Version",
        "refined": None,
    },
    "a record selector that selects an element inside a record": {
        "record": "/ExampleRecordSet/ExampleRecord[1]/Label",
        "refined": None,
    },
    "a refinement that is not an XPath": {"refined": "Note["},
    "a refinement that selects no node": {"refined": "Absent"},
    "a refinement that selects two nodes": {"refined": "*"},
    "a refinement that selects a node of another record": {
        "record": "/ExampleRecordSet/ExampleRecord[2]",
        "refined": "../ExampleRecord[1]/Note",
    },
    "a refinement rooted at the document": {
        "record": "/ExampleRecordSet/ExampleRecord[2]",
        "refined": "/ExampleRecordSet/ExampleRecord[2]/Note",
    },
    "a body that is no gap": {"body": "ex:a-gap-the-scheme-does-not-hold"},
    "a record named another way": {"record": "/ExampleRecordSet/*[local-name()='ExampleRecord'][1]"},
    "a refinement that selects an attribute": {"refined": "@Version"},
    "a finding about the document": {"record": "/ExampleRecordSet", "refined": None},
    "a finding about the document refined to one element": {
        "record": "/ExampleRecordSet",
        "refined": "ExampleRecord[1]",
    },
}


def said_in(package):
    return [
        message.replace("example-0001.tsv", "example-0001.ttl") for message in expected_findings.faulty(package.crate)
    ]


def the_same_notes_in_turtle_and_in_rows(turtle, rows, **written):
    turtle.write(FINDINGS, a_findings_file(**written))
    text = rows_of((turtle.path / FINDINGS).read_text(encoding="utf-8"))
    return said_in(turtle), said_in(named_by_rows(rows, "example-0001", text))


class TestWhereAnExpectedRowPoints:
    """Where an expected row points · adapter/profile/must/expected_findings.py, bridge:expectedFindingRows

    A row says what a finding says: the body, the record's address, the address inside it and the value. Its addresses
    are evaluated against the test's input as those of a finding are, so a test is held to the same verdict whichever
    form its notes are written in.
    """

    class TestGivenTheSameNotesInTurtleAndInRows:
        @pytest.mark.parametrize(
            "written", THE_ROW_SAYS_WHAT_THE_FINDING_DOES.values(), ids=list(THE_ROW_SAYS_WHAT_THE_FINDING_DOES)
        )
        def test_reports_what_the_turtle_reports_and_nothing_else(self, package, another_package, written):
            as_turtle, as_rows = the_same_notes_in_turtle_and_in_rows(package, another_package, **written)
            assert as_rows == as_turtle

        def test_reports_a_fault_the_turtle_reports_so_the_comparison_compares_something(
            self, package, another_package
        ):
            as_turtle, as_rows = the_same_notes_in_turtle_and_in_rows(package, another_package, refined="Absent")
            assert as_rows == as_turtle
            assert "Absent selects no node of example-0001.xml, where a finding selects exactly one" in as_rows[0]

    class TestGivenARowsFileATestNames:
        def test_reports_nothing_for_rows_that_select_the_node_each_one_is_about(self, package):
            named_by_rows(package, "example-0001")
            assert not list(expected_findings.faulty(package.crate))

        def test_reports_nothing_for_a_file_of_no_rows(self, package):
            named_by_rows(package, "example-0001", rows_file())
            assert not list(expected_findings.faulty(package.crate))

        def test_reads_a_carriage_return_alone_inside_a_quoted_cell_as_text(self, package):
            named_by_rows(package, "example-0001", rows_file(a_row(value='"a\rb"')))
            assert not list(expected_findings.faulty(package.crate))

        def test_reports_a_rows_file_that_is_not_a_file_in_the_package(self, package):
            named_by_rows(package, "example-0001")
            (package.path / "fixtures/findings/example-0001.tsv").unlink()
            said = "\n".join(expected_findings.faulty(package.crate))
            assert "bridge:expectedFindingRows names" in said
            assert "which is not a file in this package" in said

        @pytest.mark.parametrize(
            ("text", "said"),
            [
                ("?body\t?record\n", "line 1 is "),
                (rows_file(f'<{THE_GAP}>\t"/a"'), "line 2 has 2 cell(s) separated by tabs, where the header has 4"),
                (rows_file(f"<{THE_GAP}>\t/ExampleRecordSet/ExampleRecord[1]\t\t"), "is not a quoted string"),
                (rows_file(a_row(value="6")), "line 2: "),
            ],
            ids=[
                "a header that is not the columns",
                "a row that lost its tabs",
                "an unquoted record",
                "a bare number as the value",
            ],
        )
        def test_reports_a_rows_file_it_cannot_read_naming_the_line(self, package, text, said):
            named_by_rows(package, "example-0001", text)
            messages = "\n".join(expected_findings.faulty(package.crate))
            assert "example-0001: example-0001.tsv: " in messages
            assert said in messages

        def test_reports_a_row_whose_body_is_no_gap_of_the_scheme(self, package):
            named_by_rows(package, "example-0001", rows_file(a_row(body="https://example.org/synthetic-adapter/v1#x")))
            assert "is not a gap of the adapter's bridge:gapScheme" in "\n".join(
                expected_findings.faulty(package.crate)
            )

        def test_names_the_rows_file_in_what_it_reports_of_an_address(self, package):
            named_by_rows(package, "example-0001", rows_file(a_row(record="/ExampleRecordSet/ExampleRecord[9]")))
            assert (
                "example-0001: example-0001.tsv: /ExampleRecordSet/ExampleRecord[9] selects no node of example-0001.xml"
            ) in "\n".join(expected_findings.faulty(package.crate))

        def test_holds_the_rows_of_a_json_adapter_to_its_pointers(self, json_package):
            assert not list(expected_findings.faulty(json_package.crate))
            named_by_rows(json_package, "json-0001", rows_file(a_row(record="/records/9", at=None)))
            assert "'/records/9' selects no node of json-0001.json" in "\n".join(
                expected_findings.faulty(json_package.crate)
            )

    class TestGivenATestNamingBothFormsOfNotes:
        def test_checks_each_file_it_names_and_leaves_the_refusal_to_the_shapes(self, package):
            named_by_rows(package, "example-0001")
            package.edit(
                "fixtures/manifest.ttl",
                "bridge:expectedFindingRows <findings/example-0001.tsv>",
                "bridge:expectedFindingRows <findings/example-0001.tsv> ;\n    bridge:expectedFindings <findings/example-0001.ttl>",
            )
            package.write(FINDINGS, a_findings_file(body="ex:a-gap-the-scheme-does-not-hold"))
            said = "\n".join(expected_findings.faulty(package.crate))
            assert "example-0001.ttl: https://example.org/synthetic-adapter/v1#a-gap-the-scheme-does-not-hold" in said
