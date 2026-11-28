from types import SimpleNamespace

import pytest
from rdflib import Literal

import unaccounted_paths
from _accounting import paths_accounted
from _terms import BRIDGE, CASCADE, MF
from adapter_profile_world import accounting_of, named_by_rows

ACCOUNTING = "vocab/example-accounting.ttl"

NOVELTY = "/ExampleRecord/Novelty"
THE_LANGUAGE_OF_A_LABEL = "/ExampleRecord/Label/@lang"
AN_ACCESSION_BELOW_RECORDS = "/records/accession"


def case_named(crate, name):
    return next(test for test in crate.entries if crate.name_of(test) == name)


def unmarked(crate, name, path):
    mark = (case_named(crate, name), BRIDGE.testsUnaccountedSourcePath, Literal(path))
    assert mark in crate.graph, f"{name} names no {path}"
    crate.graph.remove(mark)
    return crate


def said_about(crate):
    return "\n".join(unaccounted_paths.faulty(crate))


def unaccounted(case, findings, path):
    return (
        f"{case}: {findings}: expects cascade:SourcePathNotAccounted at {path}, where a path a test's input holds is "
        "accounted for by an entry of example-accounting.ttl, or one its test case names by "
        "bridge:testsUnaccountedSourcePath"
    )


class TestAnUnaccountedPathATestCaseExpects:
    """An unaccounted path a test case expects · adapter/profile/must/unaccounted_paths.py, bridge:testsUnaccountedSourcePath

    A census finding, `cascade:SourcePathNotAccounted`, says a record holds a path the adapter's accounting names
    nowhere. A test case expects one only where it tests that finding, and names the path it tests; any other is a path
    the accounting is missing. An entry accounts for the path it names and, where it names a place, for that place in
    each form the adapter's envelopes declare.
    """

    class TestGivenTheSyntheticAdapters:
        def test_reports_nothing_for_the_xml_adapter_whose_census_cases_name_the_paths_they_test(self, crate):
            assert not said_about(crate)

        def test_reports_nothing_for_the_json_adapter_whose_census_cases_name_the_paths_they_test(self, json_crate):
            assert not said_about(json_crate)

    class TestGivenAnAdapterWhoseEnvelopesDeclareFourForms:
        def test_accounts_for_a_place_in_each_form_by_the_one_entry_written_for_it(self, json_crate):
            accounted = paths_accounted(json_crate, accounting_of(json_crate))
            assert {"/source", "/contained/source", "/resource/source", "/resource/contained/source"} <= accounted

        def test_accounts_for_the_contained_form_under_a_content_prefix_by_the_entry_written_for_it_with_none(
            self, json_crate
        ):
            accounted = paths_accounted(json_crate, accounting_of(json_crate))
            assert {"/contained/id", "/resource/contained/id"} <= accounted

        def test_accounts_for_no_path_of_a_member_no_entry_names_in_any_form(self, json_crate):
            accounted = paths_accounted(json_crate, accounting_of(json_crate))
            assert not accounted & {
                "/novelty",
                "/contained/novelty",
                "/resource/novelty",
                "/resource/contained/novelty",
            }

    class TestGivenACaseExpectingAPathItDoesNotName:
        def test_reports_the_path_and_the_case_that_holds_it(self, crate):
            said = said_about(unmarked(crate, "example-0004", NOVELTY))
            assert said == unaccounted("example-0004", "example-0004.ttl", NOVELTY)

        def test_reports_nothing_once_an_entry_of_the_accounting_names_the_path(self, package):
            written = (package.path / ACCOUNTING).read_text(encoding="utf-8")
            package.write(
                ACCOUNTING,
                written
                + f'\n[] a bridge:PathEntry ; bridge:sourcePath "{NOVELTY}" ; bridge:verdict bridge:ignored ;\n'
                + '  bridge:because "A novelty is not data about the record." .\n',
            )
            assert not said_about(unmarked(package.crate, "example-0004", NOVELTY))

        def test_reports_a_path_below_one_an_entry_names(self, crate):
            said = said_about(unmarked(crate, "example-0004", THE_LANGUAGE_OF_A_LABEL))
            assert unaccounted("example-0004", "example-0004.ttl", THE_LANGUAGE_OF_A_LABEL) in said

        def test_reports_nothing_for_a_path_whose_place_an_entry_names_in_a_form_the_adapter_declares(
            self, json_package
        ):
            json_package.edit(
                "ro-crate-metadata.json",
                '"bridge:pathOfContentInRecord": ""',
                '"bridge:pathOfContentInRecord": "/records"',
            )
            assert not said_about(unmarked(json_package.crate, "json-0005", AN_ACCESSION_BELOW_RECORDS))

        def test_reports_a_path_whose_place_an_entry_names_in_a_form_no_envelope_declares(self, json_package):
            said = said_about(unmarked(json_package.crate, "json-0005", AN_ACCESSION_BELOW_RECORDS))
            assert unaccounted("json-0005", "json-0005.ttl", AN_ACCESSION_BELOW_RECORDS) in said

    class TestGivenAnAdapterNamingNoAccounting:
        def test_says_the_adapters_bridge_source_accounting_where_it_names_none(self, crate):
            crate.graph.remove((crate.root, BRIDGE.sourceAccounting, None))
            said = said_about(unmarked(crate, "example-0004", NOVELTY))
            assert (
                f"example-0004: example-0004.ttl: expects cascade:SourcePathNotAccounted at {NOVELTY}, where a path a "
                "test's input holds is accounted for by an entry of the adapter's bridge:sourceAccounting, or "
                "one its test case names by bridge:testsUnaccountedSourcePath"
            ) in said

    class TestGivenAFindingsFileThatDoesNotParse:
        def test_reports_nothing_for_it_since_another_check_reports_the_fault(self, package):
            package.write("fixtures/findings/example-0004.ttl", "this is not turtle {")
            assert not said_about(package.crate)

    class TestGivenACaseWithNoNotesFile:
        def test_reports_nothing_for_a_path_it_names_since_a_bridge_holds_it_to_what_its_conversion_draws(self, crate):
            case = case_named(crate, "example-0004")
            crate.graph.remove((crate.graph.value(case, MF.result), BRIDGE.expectedFindings, None))
            assert not said_about(crate)

    class TestGivenACaseNamingAPathItTests:
        def test_reports_a_named_path_its_expected_findings_hold_no_census_finding_at(self, crate):
            crate.graph.add((case_named(crate, "example-0001"), BRIDGE.testsUnaccountedSourcePath, Literal(NOVELTY)))
            assert said_about(crate) == (
                f"example-0001: names {NOVELTY} by bridge:testsUnaccountedSourcePath, where its "
                "bridge:expectedFindings hold no cascade:SourcePathNotAccounted at that path"
            )

    class TestGivenTheCensusInARowsFile:
        def test_reads_the_census_rows_as_it_reads_the_census_findings(self, package):
            named_by_rows(package, "example-0004")
            assert not said_about(package.crate)

        @pytest.mark.parametrize("path", [NOVELTY, THE_LANGUAGE_OF_A_LABEL])
        def test_reports_a_row_no_entry_or_case_names_as_it_reports_the_finding(self, package, another_package, path):
            named_by_rows(package, "example-0004")
            as_rows = said_about(unmarked(package.crate, "example-0004", path))
            as_turtle = said_about(unmarked(another_package.crate, "example-0004", path))
            assert as_rows == as_turtle.replace("example-0004.ttl", "example-0004.tsv") != ""

        def test_reports_a_named_path_the_rows_hold_no_census_row_at(self, package):
            named_by_rows(package, "example-0001")
            crate = package.crate
            crate.graph.add((case_named(crate, "example-0001"), BRIDGE.testsUnaccountedSourcePath, Literal(NOVELTY)))
            assert said_about(crate) == (
                f"example-0001: names {NOVELTY} by bridge:testsUnaccountedSourcePath, where its "
                "bridge:expectedFindingRows hold no cascade:SourcePathNotAccounted at that path"
            )

        def test_keeps_a_census_row_whose_value_is_the_empty_string_as_it_keeps_the_finding(self, tmp_path):
            file = tmp_path / "rows.tsv"
            file.write_bytes(f'?body\t?record\t?at\t?value\n<{CASCADE.SourcePathNotAccounted}>\t""\t\t""\n'.encode())
            assert unaccounted_paths.census_paths_in(SimpleNamespace(rows=True, path=file)) == {""}

        def test_reports_nothing_for_rows_that_cannot_be_read_since_another_check_reports_the_fault(self, package):
            named_by_rows(package, "example-0004", "not rows\n")
            assert not said_about(package.crate)
