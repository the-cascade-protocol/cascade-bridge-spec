import pytest
from rdflib import URIRef

import expected_findings
from _codes import W3C_XML_SCHEMA_RULE_ANCHORS
from _finding_rows import parse_file
from adapter_profile_world import (
    FIXTURE,
    THE_GAP,
    a_row,
    named_by_rows,
    rows_file,
)

EXAMPLE_0003 = FIXTURE / "fixtures" / "findings" / "example-0003.tsv"


class TestWhatAnExpectedFindingIsAFindingOf:
    """What an expected finding is a finding of · adapter/profile/must/expected_findings.py

    A finding's body is a gap of the adapter's scheme, or one a Bridge writes itself: the anchor of a rule of the source
    schema, a constraint component, or a name the Bridge's own terms give.
    """

    class TestGivenTheSchemaFindingsOfExample0003:
        """given the schema findings of `example-0003`"""

        def test_classes_each_as_a_w3c_xml_schema_rule_at_the_one_element_both_were_broken_on(self):
            """classes each as a W3C XML Schema rule, at the one element both were broken on"""
            rows = parse_file(EXAMPLE_0003)
            bodies = {URIRef(row.body) for row in rows}
            assert len(rows) == 2, "the vector has two findings, both schema violations"
            assert len(bodies) == 2, "the two findings have two different bodies"
            assert bodies <= W3C_XML_SCHEMA_RULE_ANCHORS
            assert len({(row.record, row.at) for row in rows}) == 1, "both select the same node"


class TestWhereAnExpectedRowPoints:
    """Where an expected row points · adapter/profile/must/expected_findings.py, bridge:expectedFindingRows

    A row says what a finding says: the body, the record's address, the address inside it and the value. Its addresses
    are evaluated against the test's input as those of a finding are, so a test is held to the same verdict whichever
    form its notes are written in.
    """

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
