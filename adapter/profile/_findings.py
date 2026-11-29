from functools import cache
from pathlib import Path

from pyshacl import validate as shacl_validate
from rdflib import BNode, Graph
from rdflib.namespace import SH
from rdflib.plugins.sparql import processor
from rdflib.plugins.sparql.algebra import translateQuery
from rdflib.plugins.sparql.parser import parseQuery

from _crate import from_context
from _terms import BRIDGE

SHAPES = Path(__file__).resolve().parents[2] / "shapes" / "bridge.shapes.ttl"


@cache
def shapes_of(path):
    """A shapes file, parsed once a process and shared by every check that validates against it."""
    return Graph().parse(path, format="turtle")


@cache
def translated(text, base, prefixes):
    return translateQuery(parseQuery(text), base, dict(prefixes))


def parse_each_sparql_text_once(query):
    def reusing_the_parse(self, text_or_query, initBindings=None, initNs=None, base=None, DEBUG=False):  # noqa: N803
        if isinstance(text_or_query, str):
            text_or_query = translated(text_or_query, base, tuple(sorted((initNs or {}).items())))
        return query(self, text_or_query, initBindings, initNs, base, DEBUG)

    return reusing_the_parse


processor.SPARQLProcessor.query = parse_each_sparql_text_once(processor.SPARQLProcessor.query)


def named(node, graph, within=frozenset()):
    """How a reader finds the node in the file: its IRI, or what a blank node states."""
    if not isinstance(node, BNode):
        return str(node)
    paths = list(graph.objects(node, BRIDGE.sourcePath))
    if len(paths) == 1:
        return str(paths[0])
    within = within | {node}
    stated = sorted(
        f"{predicate.n3(graph.namespace_manager)} "
        + (named(value, graph, within) if isinstance(value, BNode) else value.n3(graph.namespace_manager))
        for predicate, value in graph.predicate_objects(node)
        if value not in within
    )
    return f"[ {' ; '.join(stated)} ]"


def unmet(graph, shapes, standing_for=frozenset()):
    """Each shape the graph does not meet, said as narrowly as the report allows, after the node that broke it.

    A node standing for a variable binds whatever the query binds it to, so what a shape says
    about its value is not this lint's to judge, and neither is a result whose every detail is.
    """
    _, report, _ = shacl_validate(graph, shacl_graph=shapes, advanced=True, inplace=False)

    def about_a_binding(result):
        if report.value(result, SH.value) in standing_for:
            return True
        details = list(report.objects(result, SH.detail))
        return bool(details) and all(about_a_binding(detail) for detail in details)

    def said_by(result):
        narrower = [detail for detail in report.objects(result, SH.detail) if not about_a_binding(detail)]
        if not narrower:
            yield report.value(result, SH.focusNode), str(report.value(result, SH.resultMessage) or "").strip()
        for detail in narrower:
            yield from said_by(detail)

    for found in report.objects(None, SH.result):
        if not about_a_binding(found):
            outer = report.value(found, SH.focusNode)
            for broken, message in said_by(found):
                where = [named(outer, graph)] + ([named(broken, graph)] if broken != outer else [])
                yield f"{': '.join(where)}: {message}"


def report_findings(check, context, find):
    try:
        messages = list(find(from_context(context)))
    except Exception as error:
        messages = [f"could not be checked: {error}"]
    for message in messages:
        context.result.add_issue(message, check)
    return not messages
