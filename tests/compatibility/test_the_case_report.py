"""The report of each case a run's engine hosts ran: `report.ctrf.json` for a tool, `report.md` for a person."""

import json
import sys

import pytest
from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDFS

from compatibility_tool.judge import judge_report
from compatibility_world import SYNTHETIC_ADAPTER, a_host, earl_report, engine_document, write_compatibility, writing

MF = Namespace("http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#")
MANIFEST = SYNTHETIC_ADAPTER / "fixtures" / "manifest.ttl"
LABEL = "synthetic adapter fixture cases"
NATIVE = "with engine on native"
PASSING = {
    "example-0001": "earl:passed",
    "example-0002": "earl:cantTell",
    "example-0002-and-example-0007-name-one-record": "earl:passed",
    "example-0003": "earl:passed",
    "example-0005": "earl:passed",
    "example-0008": "earl:passed",
    "example-0008-names-two-records": "earl:passed",
    "example-0001-with-no-notes-file": "earl:passed",
    "example-release-2026-01": "earl:untested",
}
FAILED_SENTENCE = "example-0001 is reported failed: a report that holds gives only passed, cantTell or untested"


def names_in_the_manifest():
    return {str(name) for name in Graph().parse(MANIFEST, format="turtle").objects(None, MF.name)}


def comment_in_the_manifest(name):
    graph = Graph().parse(MANIFEST, format="turtle")
    entry = next(graph.subjects(MF.name, Literal(name)))
    comment = graph.value(entry, RDFS.comment)
    return None if comment is None else str(comment)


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


def manifest_address(world):
    return (world.workspace / "adapter" / "fixtures" / "manifest.ttl").resolve().as_uri()


def assertion(world, test, outcome):
    return (
        f"[] a earl:Assertion ; earl:test <{manifest_address(world)}#{test}> ; "
        f"earl:result [ a earl:TestResult ; earl:outcome earl:{outcome} ] .\n"
    )


def engine_writing(world, outcomes, more="", manifest=None):
    """An engine beside the adapter whose one host writes a report of these outcomes, whatever the adapter says.

    The report names the tests at the manifest's address, or at `manifest` where another is given.
    """
    engine = world.engine_beside_adapter()
    command = writing(world.root, earl_report(manifest or manifest_address(world), outcomes) + more)
    write_compatibility(engine, engine_document([world.url("adapter")], command=command))
    return engine


@pytest.fixture(scope="class")
def clean(shared_world):
    """An adapter run by the one host of an engine, and judged to hold in every case."""
    adapter = shared_world.adapter_beside_engine()
    shared_world.tool(adapter)
    return shared_world


class TestAReportOfEveryCaseAnEngineRan:
    """A report of every case an engine ran · report.ctrf.json, report.md

    A case is one entry of an adapter's test manifest, run on one engine host. A compatibility run that has an engine
    run the manifest writes each case's result into its results directory: `report.ctrf.json` for a tool, `report.md`
    for a person. A case fails here exactly when the judge finds a fault against it, so the report and the table
    never disagree.
    """

    class TestGivenAnAdapterWhoseEveryCaseTheEnginesOneHostJudgesWell:
        """given an adapter whose every case the engine's one host judges well"""

        def test_writes_both_files(self, clean):
            """writes `report.ctrf.json` and `report.md` into the results directory"""
            assert (clean.results / "report.md").is_file()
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
        @pytest.mark.parametrize(
            ("how", "name"),
            [
                ("failed", "example-0001"),
                ("no outcome", "example-0003"),
                ("input-only passed", "example-0002"),
                ("not one of EARL's five", "example-0001"),
            ],
            ids=["failed", "no outcome", "input-only passed", "not one of EARL's five"],
        )
        def test_reports_the_case_failed_with_the_fault_as_its_message(self, world, how, name):
            """reports the case failed, with the fault as its message"""
            written = {
                "input-only passed": PASSING | {"example-0002": "earl:passed"},
                "not one of EARL's five": PASSING | {"example-0001": "earl:maybe"},
            }
            engine = (
                engine_writing(world, written[how])
                if how in written
                else world.engine_beside_adapter(canned="failed" if how == "failed" else "partial")
            )

            world.tool(engine, expected=1)

            fault = "; ".join(
                fault for fault in faults_judged(world) if fault.split(" is ")[0].split(" has ")[0].split()[-1] == name
            )
            assert fault
            case = case_named(world, name)
            assert (case["status"], case["message"]) == ("failed", fault)
            if how == "failed":
                assert fault == FAILED_SENTENCE
                assert case_named(world, "example-0003")["status"] == "passed"

    class TestGivenAReportWhoseTestsAreNamedUnderAnotherAddress:
        """given a report that names the tests at an address other than the manifest's

        A report written where the adapter was checked out elsewhere: each test is matched to its entry by its path.
        """

        def test_matches_each_test_to_its_entry_by_the_path_within_the_adapter(self, world):
            outcomes = PASSING | {"example-0001": "earl:failed"}
            engine = engine_writing(world, outcomes, manifest="file:///elsewhere/adapter/fixtures/manifest.ttl")

            world.tool(engine, expected=1)

            assert case_named(world, "example-0001")["status"] == "failed"
            assert case_named(world, "example-0001")["message"] == FAILED_SENTENCE
            assert case_named(world, "example-0003")["status"] == "passed"
            assert case_named(world, "example-0002")["status"] == "other"

    class TestGivenAHostWhoseReportCannotBeJudged:
        """given a host whose report cannot be judged

        The engine ran, or could not, and left nothing the judge can read: the table's row says why, and each case
        says the same.
        """

        @pytest.mark.parametrize("how", ["no report", "not Turtle", "setup failed"])
        def test_reports_every_case_on_that_host_failed_with_what_the_table_says_of_the_host(self, world, how):
            overrides = {
                "no report": {"canned": "none"},
                "not Turtle": {"canned": "garbled"},
                "setup failed": {"setup": [sys.executable, "-c", "raise SystemExit(1)"]},
            }[how]
            engine = world.engine_beside_adapter(**overrides)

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

        @pytest.mark.parametrize("how", ["a runtime's run", "a run that checks out only", "a refused file"])
        def test_writes_neither_file(self, world, how):
            if how == "a runtime's run":
                runtime, ci = world.runtime_under_test()
                world.tool(runtime, **ci)
            elif how == "a run that checks out only":
                world.tool(world.engine_beside_adapter(), checkout_only=True)
            else:
                world.tool(world.engine_beside_adapter(bogus=1), expected=1)

            assert not (world.results / "report.ctrf.json").exists()
            assert not (world.results / "report.md").exists()

    class TestReportMd:
        """`report.md`"""

        @pytest.fixture(scope="class")
        @classmethod
        def written(cls, shared_world):
            """One engine with a clean host listed first and a failing one second."""
            engine = shared_world.engine_beside_adapter(
                host=[a_host("second", canned="passed"), a_host("native", canned="failed")]
            )
            shared_world.tool(engine, expected=1)
            return (shared_world.results / "report.md").read_text(encoding="utf-8"), shared_world

    class TestGivenARunInCI:
        """given a run in CI"""

        @pytest.fixture(scope="class")
        @classmethod
        def ran(cls, shared_world):
            engine, event = shared_world.engine_under_test()
            variables = {
                **shared_world.ci(event=event),
                "CASCADE_REPORT_ARTIFACT": "report-engine",
                "GITHUB_RUN_ID": "77",
            }
            shared_world.tool(engine, **variables)
            return shared_world
