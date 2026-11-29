import functools

from rdflib import Graph

from _findings import SHAPES, unmet

PREFIXES_OF_FINDINGS = """@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix sh:     <http://www.w3.org/ns/shacl#> .
@prefix oa:     <http://www.w3.org/ns/oa#> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix cascade: <https://ns.cascadeprotocol.org/cascade#> .
@prefix ex:     <https://example.org/synthetic-adapter/v1#> .
"""
FINDINGS_BASE = "https://example.org/synthetic-adapter/fixtures/findings/example-0001.ttl"


@functools.cache
def finding_shapes():
    return Graph().parse(SHAPES, format="turtle")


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


def said_about_findings(*findings):
    turtle = PREFIXES_OF_FINDINGS + "\n" + "\n".join(findings)
    graph = Graph().parse(data=turtle, format="turtle", publicID=FINDINGS_BASE)
    return "\n".join(unmet(graph, finding_shapes()))
