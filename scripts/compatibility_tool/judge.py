import os
from dataclasses import dataclass, field
from pathlib import Path

from compatibility_tool import packages
from compatibility_tool.console import Status, Stop, first_line, note, report
from compatibility_tool.record import Role

EARL = "http://www.w3.org/ns/earl#"
OUTCOMES = ("passed", "failed", "cantTell", "inapplicable", "untested")
HOLDING = ("passed", "cantTell", "untested")


def outcome_name(outcome):
    if isinstance(outcome, packages.installed("rdflib").URIRef) and str(outcome).startswith(EARL):
        return str(outcome).removeprefix(EARL)
    return outcome.n3()


@dataclass
class Verdict:
    unjudged: str | None = None
    tally: dict[str, int] = field(default_factory=dict)
    faults: list[str] = field(default_factory=list)

    @property
    def holds(self):
        return self.unjudged is None and not self.faults

    def describe(self):
        if self.unjudged is not None:
            return self.unjudged
        said = ", ".join(f"{count} {name}" for name, count in sorted(self.tally.items()))
        return "; ".join(filter(None, [said, *self.faults]))


def judge_report(path):
    """A report holds when it records an outcome and every outcome is EARL's passed, cantTell or untested."""
    if path is None:
        return Verdict(unjudged="it was not run")
    if not path.is_file():
        return Verdict(unjudged="it wrote no report")
    try:
        graph = packages.installed("rdflib").Graph().parse(path, format="turtle")
    except Stop:
        raise
    except Exception as error:
        return Verdict(unjudged=f"its report does not parse as Turtle: {first_line(str(error))}")
    reported = outcomes_reported(graph)
    return Verdict(tally=tally_of(reported), faults=faults_of(reported))


def tally_of(reported):
    """Each test counted once, under the one word every outcome it is given agrees on, or `cantTell` for a mix; a result naming no test is counted on its own."""
    words = {}
    counted = [name for test, name in reported if test is None]
    for test, name in reported:
        if test is not None:
            words.setdefault(test, set()).add(name)
    counted += [next(iter(named)) if len(named) == 1 else "cantTell" for named in words.values()]
    tally = {}
    for name in counted:
        tally[name] = tally.get(name, 0) + 1
    return tally


def outcomes_reported(graph):
    """Each outcome a report gives a test, once however often it is asserted; a result naming no test is counted on its own."""
    rdflib = packages.installed("rdflib")
    found = {}
    for result, outcome in graph.subject_objects(rdflib.URIRef(EARL + "outcome")):
        tests = {
            str(test)
            for assertion in graph.subjects(rdflib.URIRef(EARL + "result"), result)
            for test in graph.objects(assertion, rdflib.URIRef(EARL + "test"))
        }
        for test in tests or {None}:
            found[(test if tests else result.n3(), outcome_name(outcome))] = test
    return [(test, name) for (_, name), test in found.items()]


def shown(test):
    if test is None:
        return "a result naming no test"
    return test.rpartition("#")[2] if "#" in test else test


def faults_of(reported):
    if not reported:
        return ["its report records no outcome"]
    faults = []
    for test, name in reported:
        if name not in OUTCOMES:
            faults.append(f"{shown(test)} is reported {name}, and {name} is not one of EARL's five outcomes")
        elif name not in HOLDING:
            faults.append(
                f"{shown(test)} is reported {name}: a report that holds gives only passed, cantTell or untested"
            )
    return sorted(faults)


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def tallied(label, rows):
    if rows:
        held = sum(bool(entry.holds) for entry in rows)
        print(f"  {label}: {held} hold, {len(rows) - held} do not")


def judge(record, options):
    print("Each runtime, judged by its EARL report")
    runs = record.conformance
    if not runs:
        report(True, f"{record.directory} names no runtime: nothing to check")
        return Status.NOTHING_TO_CHECK
    for entry in runs:
        verdict = judge_report(entry.report)
        entry.holds = verdict.holds
        entry.result = verdict.describe()
        report(
            verdict.holds,
            f"the conformance of {entry.describe()}: {'holds' if verdict.holds else 'does not hold'}; {entry.result}",
        )
    handed = [entry for entry in record.used if entry.role in (Role.UNDER_TEST, Role.VOCABULARY, Role.ADAPTER)]
    if any(entry.uncommitted_edits for entry in [*runs, *handed]):
        note("a result produced from uncommitted edits is feedback, never evidence")
    tallied(f"the runtime on {plural(len(runs), 'host')}", runs)
    return Status.OK if all(entry.holds for entry in runs) else Status.FAIL


def linked(text, url):
    return f"[{text}]({url})" if url.startswith("https://") else text


def cell(text):
    return text.replace("|", "\\|")


def result_cell(entry):
    if entry.role is Role.NOT_USED:
        return "not used"
    if entry.holds is None:
        return "—"
    return cell(f"{'✅ holds' if entry.holds else '❌ does not hold'}: {entry.result}")


def version_cell(entry):
    """A vocabulary or an adapter a Depends-On: line picked says so."""
    if entry.role in (Role.VOCABULARY, Role.ADAPTER) and entry.from_named_pull_requests:
        return f"Depends-On: {entry.how}"
    return entry.how


def table(record):
    lines = [
        f"### Compatibility of {record.directory.name}",
        "",
        "| repository | host | version | commit | result |",
        "|---|---|---|---|---|",
    ]
    for entry in record.used:
        repository = entry.repository.removesuffix(".git")
        commit = entry.commit or "—"
        shown = linked(f"`{commit[:7]}`", f"{repository}/commit/{commit}") if entry.commit else "—"
        edits = ", with uncommitted edits" if entry.uncommitted_edits else ""
        host = cell(entry.host or "—")
        lines.append(
            f"| [{entry.name}]({repository}) | {host} | {version_cell(entry)}{edits} | {shown} | {result_cell(entry)} |"
        )
    if any(entry.from_named_pull_requests for entry in record.used):
        lines += [
            "",
            "This pass is as fresh as this run: rerun it once the pull requests above have merged, and before merging.",
        ]
    return "\n".join(lines) + "\n"


def append_to_summary(text):
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")


def write_table(record, options):
    if options.mode != "ci":
        return
    written = table(record)
    (options.results / "table.md").write_text(written, encoding="utf-8")
    append_to_summary(written)
