import functools
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, SH, XSD

from _findings import SHAPES as FINDING_SHAPES
from _findings import unmet
from _terms import BRIDGE, CASCADE, OA, SCHEMA

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures" / "synthetic-adapter"
JSON_FIXTURE = ROOT / "fixtures" / "synthetic-json-adapter"
VOCABULARIES = ROOT / "fixtures" / "synthetic-vocabularies"
MUST = ROOT / "adapter" / "profile" / "must"

PREFIXES_OF_FINDINGS = """@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix sh:     <http://www.w3.org/ns/shacl#> .
@prefix oa:     <http://www.w3.org/ns/oa#> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix cascade: <https://ns.cascadeprotocol.org/cascade#> .
@prefix ex:     <https://example.org/synthetic-adapter/v1#> .
"""
FINDINGS_BASE = "https://example.org/synthetic-adapter/fixtures/findings/example-0001.ttl"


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


def envelope_named(crate, name):
    return next(
        envelope
        for envelope in crate.graph.objects(crate.root, BRIDGE.envelope)
        if str(crate.graph.value(envelope, SCHEMA.name)) == name
    )


def records_of(crate, document):
    name = str(crate.graph.value(crate.root, BRIDGE.elementNameOfEachRecord) or "")
    return document.xpath("//*[local-name()=$name]", name=name)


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


def a_row(body=THE_GAP, record="/ExampleRecordSet/ExampleRecord[1]", at="Note", value=""):
    return "\t".join([f"<{body}>", quoted(record), "" if at is None else quoted(at), value])


def rows_file(*rows):
    return "\n".join(["\t".join(THE_COLUMNS), *rows]) + "\n"


def named_by_rows(package, test, rows=None):
    """The package with a test's rows file replaced by the rows given, where it is given any."""
    if rows is not None:
        package.write(f"fixtures/findings/{test}.tsv", rows)
    return package
