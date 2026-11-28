from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, SH

from _codes import BODIES_OF_A_SCHEMA_FAILURE
from _finding_rows import RowsFileError, parse
from _json_source import selected_by
from _terms import BRIDGE, MF, OA


def local_name_of(node):
    tag = getattr(node, "tag", None)
    return tag.rpartition("}")[2] if isinstance(tag, str) else None


def namespace_of(node):
    tag = getattr(node, "tag", "")
    return tag[1:].partition("}")[0] if isinstance(tag, str) and tag.startswith("{") else ""


def step_of(element, indexed):
    name = local_name_of(element)
    namespace = namespace_of(element)
    written = name if not namespace else f"*[local-name()='{name}' and namespace-uri()='{namespace}']"
    if not indexed:
        return written
    parent = element.getparent()
    alike = [other for other in parent if other.tag == element.tag]
    return f"{written}[{alike.index(element) + 1}]"


def selector_of(element):
    steps, walked = [], element
    while walked is not None:
        steps.append(step_of(walked, walked.getparent() is not None))
        walked = walked.getparent()
    return "/" + "/".join(reversed(steps))


@dataclass(frozen=True)
class NotesFile:
    """A file of the notes a test's conversion must write, in the form its result names it: Turtle or rows."""

    iri: URIRef
    path: Path | None
    rows: bool

    @property
    def named_by(self):
        return "bridge:expectedFindingRows" if self.rows else "bridge:expectedFindings"


def notes_named_by(crate, test):
    """Each notes file a test's result names, whichever form it is written in."""
    result = crate.graph.value(test, MF.result)
    if result is None:
        return []
    return [
        NotesFile(iri, crate.file_at(iri), rows)
        for rows, predicate in ((False, BRIDGE.expectedFindings), (True, BRIDGE.expectedFindingRows))
        for iri in crate.graph.objects(result, predicate)
    ]


def rows_in(path):
    """The rows a file holds, or None where it cannot be read as rows: another check reports that."""
    try:
        return parse(path.read_text(encoding="utf-8"))
    except (RowsFileError, UnicodeDecodeError):
        return None


def schema_failures_in(notes):
    """The (record's address, address inside it or None) of each finding a notes file records of a broken schema rule.

    A finding in Turtle records one as sh:Violation. A row has no severity: a Bridge writes a broken schema rule only
    as sh:Violation, so a row of one is a violation.
    """
    if notes.path is None:
        return
    if notes.rows:
        for row in rows_in(notes.path) or []:
            if URIRef(row.body) in BODIES_OF_A_SCHEMA_FAILURE:
                yield row.record, row.at
        return
    graph = Graph()
    try:
        graph.parse(notes.path, format="turtle")
    except Exception:
        return
    for annotation in graph.subjects(RDF.type, OA.Annotation):
        if graph.value(annotation, SH.resultSeverity) != SH.Violation:
            continue
        if BODIES_OF_A_SCHEMA_FAILURE.isdisjoint(graph.objects(annotation, OA.hasBody)):
            continue
        target = graph.value(annotation, OA.hasTarget)
        selector = None if target is None else graph.value(target, OA.hasSelector)
        if selector is None:
            continue
        refined = graph.value(selector, OA.refinedBy)
        yield str(graph.value(selector, RDF.value)), None if refined is None else str(graph.value(refined, RDF.value))


def violations_recorded_on(notes, document):
    """The nodes of a document a notes file records a broken W3C schema rule on, however each address is spelled: the schema failures its adapter expects."""
    recorded = set()
    for record, _ in schema_failures_in(notes):
        recorded.update(node_selected_by(document, record))
    return recorded


def node_selected_by(document, address):
    """The one element an address selects, as a set, empty where it selects anything else."""
    try:
        chosen = document.xpath(address)
    except Exception:
        return set()
    if not isinstance(chosen, list) or len(chosen) != 1 or local_name_of(chosen[0]) is None:
        return set()
    return {chosen[0]}


def json_nodes_recorded_on(notes, value):
    """The reference tokens, from the document's value, of every node a notes file records a broken JSON
    Schema keyword on: the schema failures its adapter expects."""
    recorded = set()
    for record, at in schema_failures_in(notes):
        records = selected_by(value, record)
        if len(records) != 1:
            continue
        record_tokens, node = records[0]
        if at is None:
            recorded.add(record_tokens)
            continue
        within = selected_by(node, at)
        if len(within) == 1:
            recorded.add(record_tokens + within[0][0])
    return recorded
