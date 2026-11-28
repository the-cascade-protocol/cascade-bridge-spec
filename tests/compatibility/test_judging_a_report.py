import json
import shutil
import subprocess
import sys
import time

import pytest
from rdflib import Graph, URIRef

from compatibility_tool import judge
from compatibility_tool.judge import judge_report
from compatibility_world import FAKE_ENGINE, ROOT, SYNTHETIC_ADAPTER, SYNTHETIC_VOCABULARIES

ADAPTER_WHOSE_ENTRIES_MUST_FAIL = ROOT / "fixtures" / "synthetic-json-adapter-with-failing-entries"
EXPECTED_FAILED_CHECK = URIRef("https://ns.cascadeprotocol.org/bridge/v1-draft#expectedFailedCheck")
MANIFEST = (SYNTHETIC_ADAPTER / "fixtures" / "manifest.ttl").resolve().as_uri()
FAULTS_OF_A_REPORT = ROOT / "engine" / "faults-of-a-report.rq"
EVERY_TEST = (
    "example-0001",
    "example-0002",
    "example-0002-and-example-0007-name-one-record",
    "example-0003",
    "example-0004",
    "example-0005",
    "example-0006",
    "example-0008",
    "example-0008-names-two-records",
    "example-release-2026-01",
    "example-0001-with-its-notes-as-rows",
    "example-0003-with-its-notes-as-rows",
    "example-0004-with-its-notes-as-rows",
    "example-0005-with-its-notes-as-rows",
    "example-0001-with-no-notes-file",
)
TWO_MANIFESTS_FAULT = "more than one node holds mf:entries, so the graph holds more than one test manifest: a report is judged against one"
HUNDREDS_OF_ENTRIES = [f"case-{number:04}" for number in range(500)]


def earl(tmp_path, outcomes):
    assertions = "".join(
        f"[] a earl:Assertion ; earl:test <{MANIFEST}#{test}> ; "
        f"earl:result [ a earl:TestResult ; earl:outcome earl:{outcome} ] .\n"
        for test, outcome in outcomes.items()
    )
    path = tmp_path / "report.ttl"
    path.write_text("@prefix earl: <http://www.w3.org/ns/earl#> .\n" + assertions, encoding="utf-8")
    return path


def faults_the_query_finds(report, *manifests):
    graph = Graph().parse(report, format="turtle")
    for manifest in manifests:
        graph.parse(manifest, format="turtle", publicID=manifest)
    return [str(row.fault) for row in graph.query(FAULTS_OF_A_REPORT.read_text(encoding="utf-8"))]


def manifest_of(tmp_path, entries, input_only=()):
    manifest = tmp_path / "adapter" / "fixtures" / "manifest.ttl"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        "@prefix mf: <http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#> .\n"
        "@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .\n"
        f"<> bridge:adapter <../> ; mf:entries ( {' '.join(f'<#{entry}>' for entry in entries)} ) .\n"
        + "".join(f"<#{entry}> a bridge:InputOnlyTest .\n" for entry in input_only),
        encoding="utf-8",
    )
    return manifest.as_uri()


def report_from_elsewhere(tmp_path, outcomes):
    report = tmp_path / "report.ttl"
    report.write_text(
        "@prefix earl: <http://www.w3.org/ns/earl#> .\n"
        + "".join(
            f"[] earl:test <file:///elsewhere/adapter/fixtures/manifest.ttl#{entry}> ; "
            f"earl:result [ earl:outcome earl:{outcome} ] .\n"
            for entry, outcome in outcomes.items()
        ),
        encoding="utf-8",
    )
    return report


def entries_that_must_fail():
    manifest = ADAPTER_WHOSE_ENTRIES_MUST_FAIL / "fixtures" / "manifest.ttl"
    graph = Graph().parse(manifest, format="turtle", publicID=manifest.resolve().as_uri())
    return sorted(str(entry).rpartition("#")[2] for entry in graph.subjects(EXPECTED_FAILED_CHECK, None))


def reported_by_a_stand_in_engine(tmp_path, canned):
    report = tmp_path / "report.ttl"
    run = subprocess.run(
        [sys.executable, str(FAKE_ENGINE / "engine.py"), "--canned", canned, "test"]
        + [str(ADAPTER_WHOSE_ENTRIES_MUST_FAIL), "--earl", str(report), "--vocabularies", str(SYNTHETIC_VOCABULARIES)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    assert run.returncode == 0, run.stdout + run.stderr
    return report


def adapter_whose_crate_root(tmp_path, change):
    adapter = tmp_path / "adapter"
    shutil.copytree(SYNTHETIC_ADAPTER, adapter)
    crate_path = adapter / "ro-crate-metadata.json"
    crate = json.loads(crate_path.read_text(encoding="utf-8"))
    change(next(node for node in crate["@graph"] if node["@id"] == "./"))
    crate_path.write_text(json.dumps(crate), encoding="utf-8")
    return adapter


EVERY_PARSED_REPORT = [
    pytest.param(
        (
            "passed",
            "cantTell",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "untested",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
        ),
        id="passed or undecided",
    ),
    pytest.param(
        (
            "failed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
        ),
        id="a test reported failed",
    ),
    pytest.param(
        (
            "inapplicable",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
        ),
        id="a test reported inapplicable",
    ),
    pytest.param(
        (
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "sortOf",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
        ),
        id="outside EARL's five",
    ),
    pytest.param(("passed",), id="missing tests of the manifest"),
    pytest.param((), id="no outcome"),
    pytest.param(
        (
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
            "untested",
            "passed",
            "passed",
            "passed",
            "passed",
            "passed",
        ),
        id="input-only passed",
    ),
]


class TestJudgingAnEARLReport:
    """Judging an EARL report · engine/faults-of-a-report.rq

    An engine or a runtime writes what it found as an EARL report, one outcome per test. One query decides whether the
    report holds, and each fault it finds is a line the run prints.
    """

    class TestGivenAReportWithEveryTestPassedOrUndecided:
        def test_holds(self, tmp_path):
            report = earl(
                tmp_path,
                dict(
                    zip(
                        EVERY_TEST,
                        (
                            "passed",
                            "cantTell",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "untested",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                        ),
                        strict=True,
                    )
                ),
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert verdict.holds
            assert verdict.tally == {"passed": 13, "cantTell": 1, "untested": 1}
            assert verdict.describe() == "1 cantTell, 13 passed, 1 untested, covering all 15 of the manifest's tests"

    class TestGivenAReportAssertingOneTestTwice:
        def test_counts_the_test_once(self, tmp_path):
            report = earl(
                tmp_path,
                dict.fromkeys(EVERY_TEST, "passed")
                | {"example-0002": "cantTell", "example-release-2026-01": "untested"},
            )
            with report.open("a", encoding="utf-8") as written:
                written.write(
                    f"[] a earl:Assertion ; earl:test <{MANIFEST}#example-0001> ; "
                    "earl:result [ a earl:TestResult ; earl:outcome earl:passed ] .\n"
                )

            verdict = judge_report(report, SYNTHETIC_ADAPTER)

            assert verdict.holds
            assert verdict.tally == {"passed": 13, "cantTell": 1, "untested": 1}
            assert verdict.describe() == "1 cantTell, 13 passed, 1 untested, covering all 15 of the manifest's tests"

    class TestGivenAReportAssertingOneTestUnderTwoOutcomes:
        def test_counts_the_test_once_as_cantTell(self, tmp_path):
            """counts the test once, as `cantTell`, the word nearest 'other'"""
            report = earl(
                tmp_path,
                dict.fromkeys(EVERY_TEST, "passed")
                | {"example-0002": "cantTell", "example-release-2026-01": "untested"},
            )
            with report.open("a", encoding="utf-8") as written:
                written.write(
                    f"[] a earl:Assertion ; earl:test <{MANIFEST}#example-0001> ; "
                    "earl:result [ a earl:TestResult ; earl:outcome earl:untested ] .\n"
                )

            verdict = judge_report(report, SYNTHETIC_ADAPTER)

            assert verdict.holds
            assert verdict.tally == {"passed": 12, "cantTell": 2, "untested": 1}
            assert verdict.describe() == "2 cantTell, 12 passed, 1 untested, covering all 15 of the manifest's tests"

    class TestGivenAReportWithAFailingOutcome:
        @pytest.mark.parametrize(
            "outcome", ["failed", "inapplicable"], ids=["reported failed", "reported inapplicable"]
        )
        def test_does_not_hold(self, tmp_path, outcome):
            report = earl(
                tmp_path,
                dict(
                    zip(
                        EVERY_TEST,
                        (
                            outcome,
                            "cantTell",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                        ),
                        strict=True,
                    )
                ),
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == [
                f"example-0001 is reported {outcome}: a report that holds gives only passed, cantTell or untested"
            ]

    class TestGivenAnOutcomeOutsideEARLsFive:
        """given an outcome outside EARL's five"""

        def test_judges_the_report_not_to_hold(self, tmp_path):
            report = earl(
                tmp_path,
                dict(
                    zip(
                        EVERY_TEST,
                        (
                            "passed",
                            "cantTell",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "sortOf",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                        ),
                        strict=True,
                    )
                ),
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == [
                "example-release-2026-01 is reported sortOf, and sortOf is not one of EARL's five outcomes"
            ]

    class TestGivenAReportMissingTestsOfTheManifest:
        def test_does_not_hold(self, tmp_path):
            verdict = judge_report(earl(tmp_path, {"example-0001": "passed"}), SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == sorted(f"{test} has no outcome" for test in EVERY_TEST if test != "example-0001")

    class TestGivenAReportThatCannotBeJudged:
        @pytest.mark.parametrize(
            "write, says",
            [
                pytest.param(None, "it was not run", id="no report because the entry was never run"),
                pytest.param("", "it wrote no report", id="no report because the run wrote none"),
                pytest.param(
                    "this is not Turtle {", "its report does not parse as Turtle", id="a report that is not Turtle"
                ),
            ],
        )
        def test_does_not_hold(self, tmp_path, write, says):
            path = None if write is None else tmp_path / "report.ttl"
            if write:
                path.write_text(write, encoding="utf-8")
            verdict = judge_report(path, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.describe().startswith(says)

    class TestGivenACrateNamingItsTestManifestInAOneElementArray:
        """given a crate naming its test manifest in a one-element array"""

        def test_is_judged_by_that_manifest(self, tmp_path):
            def in_an_array(root):
                root["bridge:testManifest"] = [root["bridge:testManifest"]]

            adapter = adapter_whose_crate_root(tmp_path, in_an_array)
            verdict = judge_report(
                earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"}), adapter
            )
            assert verdict.holds, verdict.describe()

    class TestGivenAReportGivingAnInputOnlyEntryPassed:
        """given a report giving an input-only entry passed"""

        def test_does_not_hold(self, tmp_path):
            report = earl(
                tmp_path,
                dict(
                    zip(
                        EVERY_TEST,
                        (
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "untested",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                            "passed",
                        ),
                        strict=True,
                    )
                ),
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == ["input-only example-0002 is reported passed, not cantTell"]

    class TestGivenOnlyTheFaultsQueryAskedOfAReport:
        """given only the query `engine/faults-of-a-report.rq`, asked of a report"""

        @pytest.mark.parametrize("outcomes", EVERY_PARSED_REPORT)
        def test_gives_the_faults_the_judge_prints(self, tmp_path, outcomes):
            report = earl(tmp_path, dict(zip(EVERY_TEST, outcomes, strict=False)))
            rows = faults_the_query_finds(report, MANIFEST)
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert verdict.faults == rows
            assert verdict.holds == (not rows)
            for fault in rows:
                assert fault in verdict.describe()

    class TestGivenAFaultOnlyTheQueryKnows:
        def test_is_what_the_judge_prints(self, tmp_path, monkeypatch):
            query = tmp_path / "faults.rq"
            query.write_text(
                'SELECT ?entry ?fault { BIND ("a rule written only in the query" AS ?fault) }', encoding="utf-8"
            )
            monkeypatch.setattr(judge, "FAULTS_OF_A_REPORT", query)
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.describe() == "1 cantTell, 14 passed; a rule written only in the query"

    class TestGivenAReportGivingAnInputOnlyEntryUntested:
        """given a report giving an input-only entry untested"""

        def test_says_which_entry(self, tmp_path):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "untested"})
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert "input-only example-0002 is reported untested, not cantTell" in verdict.describe()

    class TestGivenAnOutcomeWrittenAsALiteral:
        def test_is_not_one_of_earls_five(self, tmp_path):
            """is not one of EARL's five"""
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            report.write_text(
                report.read_text(encoding="utf-8").replace("earl:outcome earl:passed", 'earl:outcome "passed"', 1),
                encoding="utf-8",
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert '"passed" is not one of EARL\'s five outcomes' in verdict.describe()

    class TestGivenFailedResultsNamingNoTest:
        def test_counts_each_as_its_own_fault(self, tmp_path):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            with report.open("a", encoding="utf-8") as written:
                written.write("[] earl:result [ earl:outcome earl:failed ] .\n" * 2)
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert verdict.tally["failed"] == 2
            fault = "a result naming no test is reported failed: a report that holds gives only passed, cantTell or untested"
            assert verdict.faults == [fault, fault]

    class TestGivenAReportRecordingNoOutcome:
        def test_is_that_one_fault(self, tmp_path):
            verdict = judge_report(earl(tmp_path, {}), SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == ["its report records no outcome"]
            assert verdict.describe().startswith("its report records no outcome")

        def test_says_so_when_the_manifest_cannot_be_read(self, tmp_path):
            adapter = adapter_whose_crate_root(tmp_path, lambda root: root.pop("bridge:testManifest"))
            verdict = judge_report(earl(tmp_path, {}), adapter)
            assert not verdict.holds
            assert verdict.describe() == (
                "its report records no outcome; "
                f"the adapter's test manifest could not be read: {adapter.resolve() / 'ro-crate-metadata.json'} "
                "names no bridge:testManifest"
            )

    class TestGivenAnInputOnlyEntryReportedFailing:
        """given an input-only entry reported failing"""

        @pytest.mark.parametrize(
            "outcome", ["failed", "inapplicable"], ids=["reported failed", "reported inapplicable"]
        )
        def test_is_one_fault(self, tmp_path, outcome):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": outcome})
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert verdict.faults == [
                f"example-0002 is reported {outcome}: a report that holds gives only passed, cantTell or untested"
            ]

    class TestGivenAnAdapterWhoseManifestListsEntriesThatMustFail:
        def test_refuses_a_report_giving_every_entry_passed(self, tmp_path):
            report = reported_by_a_stand_in_engine(tmp_path, "everything-passed")
            verdict = judge_report(report, ADAPTER_WHOSE_ENTRIES_MUST_FAIL)
            assert not verdict.holds
            assert verdict.faults == [f"{name} is reported passed, not failed" for name in entries_that_must_fail()]

        def test_holds_for_a_report_giving_each_entry_the_outcome_it_lists(self, tmp_path):
            report = reported_by_a_stand_in_engine(tmp_path, "listed")
            verdict = judge_report(report, ADAPTER_WHOSE_ENTRIES_MUST_FAIL)
            assert verdict.holds
            assert verdict.tally == {"failed": 49, "passed": 43}

        def test_refuses_an_entry_that_must_pass_reported_failed(self, tmp_path):
            report = reported_by_a_stand_in_engine(tmp_path, "listed")
            text = report.read_text(encoding="utf-8")
            must_pass = "#label-empty>"
            assert must_pass in text
            before, _, after = text.partition(must_pass)
            report.write_text(
                before + must_pass + after.replace("earl:outcome earl:passed", "earl:outcome earl:failed", 1),
                encoding="utf-8",
            )
            verdict = judge_report(report, ADAPTER_WHOSE_ENTRIES_MUST_FAIL)
            assert verdict.faults == [
                "label-empty is reported failed: a report that holds gives only passed, cantTell or untested"
            ]

    class TestGivenAManifestEntryWithoutAFragment:
        def test_is_named_by_its_iri(self, tmp_path):
            """is named by its IRI"""
            manifest = tmp_path / "manifest.ttl"
            manifest.write_text(
                "@prefix mf: <http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#> .\n"
                "@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .\n"
                "<> mf:entries ( <cases/one.ttl> <cases/two.ttl> ) .\n"
                "<cases/two.ttl> a bridge:InputOnlyTest .\n",
                encoding="utf-8",
            )
            one, two = (f"{tmp_path.as_uri()}/cases/{case}.ttl" for case in ("one", "two"))
            report = tmp_path / "report.ttl"
            report.write_text(
                "@prefix earl: <http://www.w3.org/ns/earl#> .\n"
                f"[] earl:test <{two}> ; earl:result [ earl:outcome earl:passed ] .\n",
                encoding="utf-8",
            )
            rows = faults_the_query_finds(report, manifest.as_uri())
            assert rows == [f"{one} has no outcome", f"input-only {two} is reported passed, not cantTell"]

    class TestGivenAGraphHoldingTwoManifests:
        """given a graph holding two manifests"""

        @pytest.mark.parametrize(
            "outcomes",
            [
                pytest.param(
                    dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"}, id="a report that holds"
                ),
                pytest.param({"example-0001": "failed"}, id="a report with a fault of its own"),
                pytest.param({}, id="a report recording no outcome"),
            ],
        )
        def test_is_that_one_fault(self, tmp_path, outcomes):
            report = earl(tmp_path, outcomes)
            other = manifest_of(tmp_path / "other", ["one", "two"])
            assert faults_the_query_finds(report, MANIFEST, other) == [TWO_MANIFESTS_FAULT]

        def test_is_that_one_fault_where_neither_names_an_adapter(self, tmp_path):
            manifests = []
            for name in ("first", "second"):
                manifest = tmp_path / f"{name}.ttl"
                manifest.write_text(
                    "@prefix mf: <http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#> .\n"
                    f"<> mf:entries ( <cases/{name}.ttl> ) .\n",
                    encoding="utf-8",
                )
                manifests.append(manifest.as_uri())
            report = earl(tmp_path, {"example-0001": "passed"})
            assert faults_the_query_finds(report, *manifests) == [TWO_MANIFESTS_FAULT]

        def test_is_what_the_judge_prints(self, tmp_path):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            with report.open("a", encoding="utf-8") as written:
                written.write(
                    "@prefix mf: <http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#> .\n"
                    "@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .\n"
                    "<file:///elsewhere/adapter/fixtures/manifest.ttl> bridge:adapter <file:///elsewhere/adapter/> ;\n"
                    "  mf:entries ( <file:///elsewhere/adapter/fixtures/manifest.ttl#one> ) .\n"
                )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == [TWO_MANIFESTS_FAULT]
            assert verdict.describe() == f"1 cantTell, 14 passed; {TWO_MANIFESTS_FAULT}"

        def test_is_no_fault_when_it_is_the_one_manifest_read_twice(self, tmp_path):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            assert faults_the_query_finds(report, MANIFEST, MANIFEST) == []

    class TestGivenAnInputOnlyEntryReportedOutsideEARLsFive:
        """given an input-only entry reported outside EARL's five"""

        @pytest.mark.parametrize(
            "written, reported",
            [("earl:sortOf", "sortOf"), ('"cantTell"', '"cantTell"')],
            ids=["an outcome of no EARL term", "an outcome written as a literal"],
        )
        def test_is_one_fault(self, tmp_path, written, reported):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            report.write_text(
                report.read_text(encoding="utf-8").replace("earl:outcome earl:cantTell", f"earl:outcome {written}"),
                encoding="utf-8",
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert verdict.faults == [
                f"example-0002 is reported {reported}, and {reported} is not one of EARL's five outcomes"
            ]

    class TestGivenAReportOnAManifestOfHundredsOfEntries:
        def test_is_judged_in_under_30_seconds(self, tmp_path):
            manifest = manifest_of(tmp_path, HUNDREDS_OF_ENTRIES)
            report = report_from_elsewhere(tmp_path, dict.fromkeys(HUNDREDS_OF_ENTRIES[:-1], "passed"))
            started = time.perf_counter()
            rows = faults_the_query_finds(report, manifest)
            assert rows == [f"{HUNDREDS_OF_ENTRIES[-1]} has no outcome"]
            assert time.perf_counter() - started < 30

    class TestGivenAReportOnHundredsOfInputOnlyEntries:
        """given a report on hundreds of input-only entries"""

        def test_is_judged_in_under_30_seconds(self, tmp_path):
            manifest = manifest_of(tmp_path, HUNDREDS_OF_ENTRIES, input_only=HUNDREDS_OF_ENTRIES)
            outcomes = dict.fromkeys(HUNDREDS_OF_ENTRIES[:-1], "cantTell") | {HUNDREDS_OF_ENTRIES[-1]: "passed"}
            report = report_from_elsewhere(tmp_path, outcomes)
            started = time.perf_counter()
            rows = faults_the_query_finds(report, manifest)
            assert rows == [f"input-only {HUNDREDS_OF_ENTRIES[-1]} is reported passed, not cantTell"]
            assert time.perf_counter() - started < 30
