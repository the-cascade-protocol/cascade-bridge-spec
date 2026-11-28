import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rdflib import Graph, URIRef
from rdflib.namespace import SH
from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _accounting import accounting_of, paths_accounted
from _crate import file_name_of
from _findings import report_findings
from _selectors import notes_named_by, rows_in
from _terms import BRIDGE, CASCADE, OA


def census_paths_in(notes):
    """The sh:value of each census finding a notes file holds, or None where it cannot be read."""
    if notes.rows:
        rows = rows_in(notes.path)
        if rows is None:
            return None
        return {
            str(row.value)
            for row in rows
            if URIRef(row.body) == CASCADE.SourcePathNotAccounted and row.value is not None
        }
    graph = Graph()
    try:
        graph.parse(notes.path, format="turtle", publicID=str(notes.iri))
    except Exception:
        return None
    return {
        str(value)
        for finding in graph.subjects(OA.hasBody, CASCADE.SourcePathNotAccounted)
        for value in graph.objects(finding, SH.value)
    }


def faulty(crate):
    accounted = paths_accounted(crate, accounting_of(crate))
    named = crate.graph.value(crate.root, BRIDGE.sourceAccounting)
    accounting_file = "the adapter's bridge:sourceAccounting" if named is None else file_name_of(named)
    for test in crate.entries:
        name = crate.name_of(test)
        notes = notes_named_by(crate, test)
        readable = [(file, census_paths_in(file)) for file in notes if file.path is not None]
        if any(paths is None for _, paths in readable):
            continue
        tested = {str(value) for value in crate.graph.objects(test, BRIDGE.testsUnaccountedSourcePath)}
        expected = set().union(*(paths for _, paths in readable))
        for file, paths in readable:
            for source_path in sorted(paths - accounted - tested):
                yield (
                    f"{name}: {file.path.name}: expects cascade:SourcePathNotAccounted at {source_path}, where a path "
                    f"a test's input holds is accounted for by an entry of {accounting_file}, or one its test case "
                    "names by bridge:testsUnaccountedSourcePath"
                )
        if not notes:
            continue
        held = " and ".join(file.named_by for file in notes)
        for source_path in sorted(tested - expected):
            yield (
                f"{name}: names {source_path} by bridge:testsUnaccountedSourcePath, "
                f"where its {held} hold no cascade:SourcePathNotAccounted at that path"
            )


@requirement(name="Unaccounted paths a test case expects")
class UnaccountedPaths(PyFunctionCheck):
    """A census finding a test case expects is at a path an entry of the accounting names, or one the case names as the path it tests."""

    @check(name="every expected cascade:SourcePathNotAccounted is at a path the accounting or its test case names")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, faulty)
