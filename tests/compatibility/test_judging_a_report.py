from compatibility_tool.judge import judge_report

TEST = "https://example.org/rules#"


def earl(tmp_path, outcomes, also=""):
    assertions = "".join(
        f"[] a earl:Assertion ; earl:test <{TEST}{test}> ; "
        f"earl:result [ a earl:TestResult ; earl:outcome {outcome if ':' in outcome else 'earl:' + outcome} ] .\n"
        for test, outcome in outcomes.items()
    )
    path = tmp_path / "report.ttl"
    path.write_text("@prefix earl: <http://www.w3.org/ns/earl#> .\n" + assertions + also, encoding="utf-8")
    return path


class TestJudgingAnEARLReport:
    """Judging an EARL report · compatibility_tool/judge.py

    A runtime writes what it found as an EARL report, one outcome per test. The report holds when it records an
    outcome and every outcome is passed, cantTell or untested, and each fault is a line the run prints.
    """

    class TestGivenAReportWithEveryTestPassedOrUndecided:
        def test_holds(self, tmp_path):
            verdict = judge_report(earl(tmp_path, {"one": "passed", "two": "cantTell", "three": "untested"}))
            assert verdict.holds
            assert verdict.describe() == "1 cantTell, 1 passed, 1 untested"

    class TestGivenAReportWithAFailingOutcome:
        def test_does_not_hold_naming_the_test(self, tmp_path):
            """does not hold, naming the test"""
            verdict = judge_report(earl(tmp_path, {"one": "passed", "two": "failed", "three": "inapplicable"}))
            assert not verdict.holds
            assert verdict.faults == [
                "three is reported inapplicable: a report that holds gives only passed, cantTell or untested",
                "two is reported failed: a report that holds gives only passed, cantTell or untested",
            ]

    class TestGivenAnOutcomeThatIsNotOneOfEARLsFive:
        """given an outcome that is not one of EARL's five"""

        def test_does_not_hold(self, tmp_path):
            verdict = judge_report(earl(tmp_path, {"one": "earl:pass"}))
            assert verdict.faults == ["one is reported pass, and pass is not one of EARL's five outcomes"]

    class TestGivenAReportRecordingNoOutcome:
        def test_does_not_hold(self, tmp_path):
            verdict = judge_report(earl(tmp_path, {}))
            assert verdict.describe() == "its report records no outcome"

    class TestGivenAResultNamingNoTest:
        def test_is_counted_on_its_own(self, tmp_path):
            verdict = judge_report(earl(tmp_path, {"one": "passed"}, "[] earl:outcome earl:failed .\n"))
            assert verdict.tally == {"passed": 1, "failed": 1}
            assert "a result naming no test is reported failed" in verdict.describe()

    class TestGivenATestGivenTwoOutcomes:
        def test_is_tallied_once_as_cant_tell(self, tmp_path):
            """is tallied once, as cantTell"""
            also = f"[] earl:test <{TEST}one> ; earl:result [ earl:outcome earl:untested ] .\n"
            verdict = judge_report(earl(tmp_path, {"one": "passed"}, also))
            assert verdict.holds
            assert verdict.tally == {"cantTell": 1}

    class TestGivenAFileThatIsNotTurtle:
        def test_is_not_judged(self, tmp_path):
            report = tmp_path / "report.ttl"
            report.write_text("not turtle", encoding="utf-8")
            assert "does not parse as Turtle" in judge_report(report).describe()

    class TestGivenNoReport:
        def test_is_not_judged(self, tmp_path):
            assert judge_report(tmp_path / "absent.ttl").describe() == "it wrote no report"
            assert judge_report(None).describe() == "it was not run"
