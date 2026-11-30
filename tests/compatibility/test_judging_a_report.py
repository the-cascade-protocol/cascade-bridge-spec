import subprocess
import sys

from rdflib import Graph, URIRef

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
    "example-0005",
    "example-0008",
    "example-0009",
    "example-0010",
    "example-0008-names-two-records",
    "example-release-2026-01",
    "example-0001-with-no-notes-file",
)
TWO_MANIFESTS_FAULT = "more than one node holds mf:entries, so the graph holds more than one test manifest: a report is judged against one"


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


def manifest_of(tmp_path, entries):
    manifest = tmp_path / "adapter" / "fixtures" / "manifest.ttl"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        "@prefix mf: <http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#> .\n"
        "@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .\n"
        f"<> bridge:adapter <../> ; mf:entries ( {' '.join(f'<#{entry}>' for entry in entries)} ) .\n",
        encoding="utf-8",
    )
    return manifest.as_uri()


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
                        ),
                        strict=True,
                    )
                ),
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert verdict.holds
            assert verdict.tally == {"passed": 9, "cantTell": 1, "untested": 1}
            assert verdict.describe() == "1 cantTell, 9 passed, 1 untested, covering all 11 of the manifest's tests"

    class TestGivenAReportWithAFailingOutcome:
        def test_does_not_hold(self, tmp_path):
            report = earl(
                tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0001": "failed", "example-0002": "cantTell"}
            )
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == [
                "example-0001 is reported failed: a report that holds gives only passed, cantTell or untested"
            ]

    class TestGivenAnOutcomeOutsideEARLsFive:
        """given an outcome outside EARL's five"""

        def test_judges_the_report_not_to_hold(self, tmp_path):
            report = earl(
                tmp_path,
                dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell", "example-release-2026-01": "sortOf"},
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
        def test_does_not_hold(self, tmp_path):
            verdict = judge_report(None, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.describe().startswith("it was not run")

    class TestGivenAReportGivingAnInputOnlyEntryPassed:
        """given a report giving an input-only entry passed"""

        def test_does_not_hold(self, tmp_path):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-release-2026-01": "untested"})
            verdict = judge_report(report, SYNTHETIC_ADAPTER)
            assert not verdict.holds
            assert verdict.faults == ["input-only example-0002 is reported passed, not cantTell"]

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
            assert verdict.tally == {"failed": 14, "passed": 9}

    class TestGivenAGraphHoldingTwoManifests:
        """given a graph holding two manifests"""

        def test_is_that_one_fault(self, tmp_path):
            report = earl(tmp_path, dict.fromkeys(EVERY_TEST, "passed") | {"example-0002": "cantTell"})
            other = manifest_of(tmp_path / "other", ["one", "two"])
            assert faults_the_query_finds(report, MANIFEST, other) == [TWO_MANIFESTS_FAULT]
