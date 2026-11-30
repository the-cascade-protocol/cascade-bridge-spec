"""The report of each case a run's engine hosts ran: `report.ctrf.json`."""

import json
import sys

import pytest
from rdflib import Graph, Namespace

from compatibility_tool.judge import judge_report
from compatibility_world import SYNTHETIC_ADAPTER

MF = Namespace("http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#")
MANIFEST = SYNTHETIC_ADAPTER / "fixtures" / "manifest.ttl"
NATIVE = "with engine on native"
PASSING = {
    "example-0001": "earl:passed",
    "example-0002": "earl:cantTell",
    "example-0002-and-example-0007-name-one-record": "earl:passed",
    "example-0003": "earl:passed",
    "example-0005": "earl:passed",
    "example-0008": "earl:passed",
    "example-0009": "earl:passed",
    "example-0010": "earl:passed",
    "example-0008-names-two-records": "earl:passed",
    "example-0001-with-no-notes-file": "earl:passed",
    "example-release-2026-01": "earl:untested",
}
FAILED_SENTENCE = "example-0001 is reported failed: a report that holds gives only passed, cantTell or untested"


def names_in_the_manifest():
    return {str(name) for name in Graph().parse(MANIFEST, format="turtle").objects(None, MF.name)}


def report_of(world):
    return json.loads((world.results / "report.ctrf.json").read_text(encoding="utf-8"))


def cases_of(world):
    return report_of(world)["results"]["tests"]


def case_named(world, name):
    (found,) = (case for case in cases_of(world) if case["name"] == name)
    return found


def faults_judged(world, host=1):
    report = world.results / "earl" / f"adapter-on-host-{host}.ttl"
    return judge_report(report, world.workspace / "adapter").faults


@pytest.fixture(scope="class")
def clean(shared_world):
    """An adapter run by the one host of an engine, and judged to hold in every case."""
    adapter = shared_world.adapter_beside_engine()
    shared_world.tool(adapter)
    return shared_world


class TestAReportOfEveryCaseAnEngineRan:
    """A report of every case an engine ran · report.ctrf.json

    A case is one entry of an adapter's test manifest, run on one engine host. A compatibility run that has an engine
    run the manifest writes each case's result into its results directory as `report.ctrf.json`. A case fails here
    exactly when the judge finds a fault against it, so the report and the table never disagree.
    """

    class TestGivenAnAdapterWhoseEveryCaseTheEnginesOneHostJudgesWell:
        """given an adapter whose every case the engine's one host judges well"""

        def test_writes_the_report(self, clean):
            """writes `report.ctrf.json` into the results directory"""
            report = report_of(clean)
            assert report["reportFormat"] == "CTRF"
            assert {"tool", "summary", "tests"} <= set(report["results"])

        def test_reports_passed_as_passed_cantTell_as_other_and_untested_as_skipped(self, clean):
            """reports `passed` as passed, `cantTell` as other and `untested` as skipped"""
            by_name = {name: case_named(clean, name) for name in PASSING}

            for name, outcome in PASSING.items():
                word = outcome.removeprefix("earl:")
                assert by_name[name]["extra"]["outcome"] == [word]
                assert by_name[name]["status"] == {"passed": "passed", "cantTell": "other", "untested": "skipped"}[word]

    class TestGivenACaseTheJudgeHoldsAFaultAgainst:
        def test_reports_the_case_failed_with_the_fault_as_its_message(self, world):
            """reports the case failed, with the fault as its message"""
            world.tool(world.engine_beside_adapter(canned="failed"), expected=1)

            assert faults_judged(world) == [FAILED_SENTENCE]
            case = case_named(world, "example-0001")
            assert (case["status"], case["message"]) == ("failed", FAILED_SENTENCE)
            assert case_named(world, "example-0003")["status"] == "passed"

    class TestGivenAHostWhoseReportCannotBeJudged:
        """given a host whose report cannot be judged

        The engine ran, or could not, and left nothing the judge can read: the table's row says why, and each case
        says the same.
        """

        def test_reports_every_case_on_that_host_failed_with_what_the_table_says_of_the_host(self, world):
            engine = world.engine_beside_adapter(setup=[sys.executable, "-c", "raise SystemExit(1)"])

            world.tool(engine, expected=1)

            said = world.record()["repositories"]["adapter"]["result"]
            assert said
            assert len(cases_of(world)) == len(names_in_the_manifest())
            assert {(case["status"], case["message"]) for case in cases_of(world)} == {("failed", said)}

    class TestGivenAnAdapterWhoseTestManifestCannotBeRead:
        def test_reports_one_failed_case_that_names_the_manifest_and_says_why(self, world):
            engine = world.engine_beside_adapter()
            (world.workspace / "adapter" / "fixtures" / "manifest.ttl").write_text("not turtle {\n", encoding="utf-8")

            world.tool(engine, expected=1)

            (case,) = cases_of(world)
            assert case["name"] == "the adapter's test manifest"
            assert case["status"] == "failed"
            assert case["message"].startswith("the adapter's test manifest could not be read:")
            assert case["suite"] == ["adapter", NATIVE]
            description = case["extra"]["levels"][0]["description"]
            assert "could not be read" in description
            assert "0 cases" not in description

    class TestGivenARunInWhichNoEngineRunsAnAdapter:
        """given a run in which no engine runs an adapter

        A runtime's or a vocabulary's run is judged by the conformance report, which has its own page; a run that
        stops before the engines has nothing case by case to say.
        """

        def test_writes_no_report(self, world):
            runtime, ci = world.runtime_under_test()
            world.tool(runtime, **ci)

            assert not (world.results / "report.ctrf.json").exists()
