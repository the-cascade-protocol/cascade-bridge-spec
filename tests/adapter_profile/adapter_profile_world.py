import functools
from pathlib import Path

from lxml import etree
from pyshacl import validate
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, SH, XSD

from _findings import SHAPES as FINDING_SHAPES
from _findings import unmet
from _selectors import step_of
from _terms import BRIDGE, CASCADE, MF, OA, SCHEMA

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures" / "synthetic-adapter"
JSON_FIXTURE = ROOT / "fixtures" / "synthetic-json-adapter"
VOCABULARIES = ROOT / "fixtures" / "synthetic-vocabularies"
MUST = ROOT / "adapter" / "profile" / "must"

PREFIXES_OF_AN_ACCOUNTING = """@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix ex:     <https://example.org/synthetic-adapter/v1#> .
"""

PREFIXES_OF_FINDINGS = """@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix sh:     <http://www.w3.org/ns/shacl#> .
@prefix oa:     <http://www.w3.org/ns/oa#> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix cascade: <https://ns.cascadeprotocol.org/cascade#> .
@prefix ex:     <https://example.org/synthetic-adapter/v1#> .
"""
FINDINGS_BASE = "https://example.org/synthetic-adapter/fixtures/findings/example-0001.ttl"

CARRIED = "bridge:carried"
CARRIED_IN_PART = "bridge:carriedInPart"
REDUNDANT_WITH = "bridge:redundantWith"
CONSUMED = "bridge:consumed"
NO_HOME = "bridge:noHome"
IGNORED = "bridge:ignored"

THE_CONCERNS = [
    "bridge:concernCodes",
    "bridge:concernDates",
    "bridge:concernReferences",
    "bridge:concernIdentity",
    "bridge:concernText",
]
AT_MOST_ONE_CONCERN = (
    "A bridge:concern is at most one, one of bridge:concernCodes, bridge:concernDates, bridge:concernReferences, "
    "bridge:concernIdentity, bridge:concernText."
)


@functools.cache
def shapes_in(path):
    return Graph().parse(path, format="turtle")


def unmet_over(turtle, shapes, base=None):
    return list(unmet(Graph().parse(data=turtle, format="turtle", publicID=base), shapes_in(shapes)))


def said_over(turtle, shapes, base=None):
    return "\n".join(unmet_over(turtle, shapes, base))


def a_finding(
    body="ex:no-term-for-a-free-text-note",
    severity="sh:Info",
    source="<../in/example-0001.xml>",
    record="/ExampleRecordSet/ExampleRecord[1]",
    refined=None,
    selector=None,
    motivation="oa:classifying",
    value=None,
    occurrences=None,
    path=None,
    focus=None,
):
    if selector is None and record is not None:
        refinement = "" if refined is None else f' ; oa:refinedBy [ a oa:XPathSelector ; rdf:value "{refined}" ]'
        selector = f'[ a oa:XPathSelector ; rdf:value "{record}"{refinement} ]'
    target = [f"oa:hasSource {source}"] + ([] if selector is None else [f"oa:hasSelector {selector}"])
    written = ["[] a oa:Annotation", f"oa:hasTarget [ {' ; '.join(target)} ]"]
    written += [
        f"{predicate} {term}"
        for predicate, term in (
            ("oa:hasBody", body),
            ("oa:motivatedBy", motivation),
            ("sh:resultSeverity", severity),
            ("sh:value", value),
            ("cascade:occurrenceCount", occurrences),
            ("sh:resultPath", path),
            ("sh:focusNode", focus),
        )
        if term is not None
    ]
    return " ;\n  ".join(written) + " .\n"


def an_output_validation_finding(**changed):
    return a_finding(
        **{
            "body": "sh:MinCountConstraintComponent",
            "severity": "sh:Violation",
            "path": "ex:status",
            "focus": "ex:record-1",
            **changed,
        }
    )


def findings_file(*findings):
    return PREFIXES_OF_FINDINGS + "\n" + "\n".join(findings)


def said_about_findings(*findings):
    return said_over(findings_file(*findings), FINDING_SHAPES, FINDINGS_BASE)


def shape_file_messages(crate, shapes_file):
    _, report, _ = validate(crate.graph, shacl_graph=shapes_in(MUST / shapes_file), advanced=True)
    return "\n".join(
        str(report.value(result, SH.resultMessage)) for result in report.subjects(RDF.type, SH.ValidationResult)
    )


def accounting_of(crate):
    named = crate.graph.value(crate.root, BRIDGE.sourceAccounting)
    assert named is not None, "the synthetic adapter names no bridge:sourceAccounting"
    return Graph().parse(crate.file_at(named), format="turtle")


def envelope_named(crate, name):
    return next(
        envelope
        for envelope in crate.graph.objects(crate.root, BRIDGE.envelope)
        if str(crate.graph.value(envelope, SCHEMA.name)) == name
    )


def records_of(crate, document):
    name = str(crate.graph.value(crate.root, BRIDGE.elementNameOfEachRecord) or "")
    return document.xpath("//*[local-name()=$name]", name=name)


def cases(crate):
    """Each (name, expected findings graph, records) a test of the manifest names an input and findings for."""
    for test in crate.entries:
        result = crate.graph.value(test, MF.result)
        expected = None if result is None else crate.graph.value(result, BRIDGE.expectedFindings)
        action = crate.graph.value(test, MF.action)
        source = None if action is None else crate.graph.value(action, BRIDGE.input)
        if expected is None or source is None:
            continue
        graph = Graph().parse(crate.file_at(expected), format="turtle")
        yield crate.name_of(test), graph, records_of(crate, etree.parse(str(crate.file_at(source))))


def below_the_record(source_path):
    """The path an XPath evaluates from the record element, which is the step a bridge:sourcePath starts at."""
    return source_path.removeprefix("/").split("/", 1)[1]


def refinement_of(record, element):
    steps, walked = [], element
    while walked is not None and walked is not record:
        steps.append(step_of(walked, True))
        walked = walked.getparent()
    return "/".join(reversed(steps)) or None


def selected_by(graph, finding):
    selector = graph.value(graph.value(finding, OA.hasTarget), OA.hasSelector)
    refined = graph.value(selector, OA.refinedBy)
    return str(graph.value(selector, RDF.value)), None if refined is None else str(graph.value(refined, RDF.value))


THE_GAP = "https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note"
THE_COLUMNS = ("?body", "?record", "?at", "?value")
ESCAPES = (("\\", "\\\\"), ('"', '\\"'), ("\t", "\\t"), ("\n", "\\n"), ("\r", "\\r"))


def quoted(text):
    for character, escape in ESCAPES:
        text = text.replace(character, escape)
    return f'"{text}"'


def cell_of(term):
    """A finding's sh:value as a row's cell holds it: N-Triples, or the empty cell where it has none."""
    if term is None:
        return ""
    if isinstance(term, URIRef):
        return f"<{term}>"
    if term.language:
        return f"{quoted(str(term))}@{term.language}"
    if term.datatype not in (None, XSD.string):
        return f"{quoted(str(term))}^^<{term.datatype}>"
    return quoted(str(term))


def a_row(body=THE_GAP, record="/ExampleRecordSet/ExampleRecord[1]", at="Note", value="", count=None):
    cells = [f"<{body}>", quoted(record), "" if at is None else quoted(at), value]
    return "\t".join(cells + ([] if count is None else [str(count)]))


def rows_file(*rows, count=False):
    return "\n".join(["\t".join([*THE_COLUMNS, *(["?count"] if count else [])]), *rows]) + "\n"


def rows_of(turtle):
    """The rows a findings file in Turtle says, one line each: what a conversion writes with --finding-rows."""
    graph = Graph().parse(data=turtle, format="turtle")
    said = []
    for finding in graph.subjects(RDF.type, OA.Annotation):
        selector = graph.value(graph.value(finding, OA.hasTarget), OA.hasSelector)
        refined = graph.value(selector, OA.refinedBy)
        count = graph.value(finding, CASCADE.occurrenceCount)
        said.append(
            (
                str(graph.value(finding, OA.hasBody)),
                str(graph.value(selector, RDF.value)),
                None if refined is None else str(graph.value(refined, RDF.value)),
                cell_of(graph.value(finding, SH.value)),
                None if count is None or int(count) == 1 else int(count),
            )
        )
    counted = any(count is not None for *_, count in said)
    return rows_file(
        *[
            a_row(*row[:4], count=row[4] if row[4] is not None else ("" if counted else None))
            for row in sorted(said, key=lambda row: tuple("" if cell is None else str(cell) for cell in row))
        ],
        count=counted,
    )


def named_by_rows(package, test, rows=None):
    """The package with a test's expected findings named as rows: those its Turtle file says, or the ones given."""
    ttl = package.path / f"fixtures/findings/{test}.ttl"
    text = rows_of(ttl.read_text(encoding="utf-8")) if rows is None else rows
    package.write(f"fixtures/findings/{test}.tsv", text)
    package.edit(
        "fixtures/manifest.ttl",
        f"bridge:expectedFindings <findings/{test}.ttl>",
        f"bridge:expectedFindingRows <findings/{test}.tsv>",
    )
    return package
