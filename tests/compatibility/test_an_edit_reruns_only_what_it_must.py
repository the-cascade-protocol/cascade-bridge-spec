import pytest

from edited import decide
from rerun import rerun_when_edited

URL = "https://github.com/o/r/pull/1"
LINE = f"Depends-On: {URL}"
LINES = ["the Depends-On: lines changed"]
BASE = ["the base changed"]


def edit(description, head_repository="o/r", **changes):
    return {
        "action": "edited",
        "changes": changes,
        "pull_request": {
            "number": 7,
            "body": description,
            "head": {"sha": "h1", "repo": {"full_name": head_repository}},
        },
    }


def body_edit(before, after, head_repository="o/r", **more):
    return edit(after, head_repository, body={"from": before}, **more)


DECISIONS = {
    "a title only": (edit("x", title={"from": "old"}), []),
    "a line added": (body_edit("intro", f"intro\n{LINE}"), LINES),
    "a line cut": (body_edit(f"intro\n{LINE}", "intro"), LINES),
    "a retarget": (edit("x", base={"ref": {"from": "main"}, "sha": {"from": "abc"}}), BASE),
    "not an edit": ({"action": "synchronize", "pull_request": edit("x")["pull_request"]}, []),
}


def run(identifier=1, status="completed", attempt=1, number=7, head="h1", **more):
    return {
        "id": identifier,
        "run_number": identifier,
        "status": status,
        "run_attempt": attempt,
        "head_sha": head,
        "pull_requests": [{"number": number}],
        "head_repository": {"full_name": "o/r"},
        **more,
    }


def finish(status):
    def hook(found):
        found["status"] = "completed"
        return status

    return hook


def ignore(status):
    return lambda found: status


def restart(status):
    def hook(found):
        found["run_attempt"] += 1
        found["status"] = "queued"
        return status

    return hook


class Fake:
    def __init__(self, runs, cancel=None, force=None, rerun=None):
        self.runs = {found["id"]: found for found in runs}
        self.calls = []
        self.hooks = {
            "cancel": cancel or finish(202),
            "force-cancel": force or finish(202),
            "rerun": rerun or restart(201),
        }

    def get(self, path):
        if "/pulls/" in path:
            return {"head": {"sha": "h1"}}
        if "/workflows/" in path:
            return {"workflow_runs": [dict(found) for found in self.runs.values()]}
        return dict(self.runs[int(path.rsplit("/", 1)[1])])

    def post(self, path):
        *_, identifier, verb = path.split("/")
        self.calls.append(f"{verb} {identifier}")
        return self.hooks[verb](self.runs[int(identifier)])


def acting(runs, **hooks):
    return Fake(runs, **hooks), body_edit("", LINE)


LATEST_RUN = {
    "a completed run": (acting([run()]), ["rerun 1"], 0, "re-ran run 1"),
    "a run in progress": (acting([run(status="in_progress")]), ["cancel 1", "rerun 1"], 0, "is in_progress"),
    "a run awaiting approval": (acting([run(status="action_required")]), [], 0, "approval"),
}
NOT_OBEYED = {
    "a run that ignores cancel and force-cancel": (
        acting([run(status="in_progress")], cancel=ignore(202), force=ignore(202)),
        ["cancel 1", "force-cancel 1"],
        1,
        "force-cancel",
    ),
}


def acted_as_listed(case, calls, exit_code, said, capsys):
    api, event = case

    assert rerun_when_edited(event, ["check.yml"], "o/r", api, sleep=lambda seconds: None) == exit_code

    assert api.calls == calls
    assert said in capsys.readouterr().out


class TestReRunningACheckWhenADescriptionIsEdited:
    """Re-running a check when a description is edited · .github/actions/rerun-when-edited

    Editing a description starts no run of the check, so this action re-runs the latest one when the edit changed a
    `Depends-On:` line or the base, and only then.
    """

    class TestGivenAnEditToAPullRequest:
        @pytest.mark.parametrize(("event", "expected"), DECISIONS.values(), ids=DECISIONS)
        def test_reruns_only_when_it_changed_what_a_run_reads(self, event, expected):
            assert decide(event) == expected

    class TestGivenTheLatestRunOfAWorkflowOnThePullRequestsHead:
        """given the latest run of a workflow on the pull request's head"""

        @pytest.mark.parametrize(("case", "calls", "exit_code", "said"), LATEST_RUN.values(), ids=LATEST_RUN)
        def test_cancels_a_run_that_has_not_finished_and_re_runs_it_unless_it_awaits_approval(
            self, case, calls, exit_code, said, capsys
        ):
            """cancels a run that has not finished, re-runs it unless it awaits approval, and says what it did"""
            acted_as_listed(case, calls, exit_code, said, capsys)

    class TestGivenARunThatIsNotStoppedOrRestartedWhenAsked:
        """given a run that is not stopped or restarted when asked"""

        @pytest.mark.parametrize(("case", "calls", "exit_code", "said"), NOT_OBEYED.values(), ids=NOT_OBEYED)
        def test_makes_the_calls_listed_for_the_refusal_and_exits_as_listed(self, case, calls, exit_code, said, capsys):
            """makes the calls listed for the refusal, exits as listed for it and says what to do"""
            acted_as_listed(case, calls, exit_code, said, capsys)
