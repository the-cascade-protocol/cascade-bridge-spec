import sys
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rdflib import BNode, Graph, URIRef, Variable
from rdflib.namespace import DCTERMS, RDF, SH
from rdflib.plugins.sparql import prepareQuery
from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _codes import gaps_of
from _crate import file_name_of
from _findings import SHAPES, report_findings, unmet
from _json_source import RFC_6901, syntax_of
from _terms import BRIDGE, OA


def constructed(template, subject, predicate):
    return {triple[2] for triple in template if triple[0] == subject and triple[1] == predicate}


def targets_of(template):
    """Each annotation the template constructs, paired with every node it targets."""
    for triple in template:
        if triple[1] == RDF.type and triple[2] == OA.Annotation:
            yield triple[0], constructed(template, triple[0], OA.hasTarget)


def listed(terms):
    return ", ".join(term.n3() for term in sorted(terms))


def constructs(template):
    """The graph a query constructs, each variable standing for the node or value it binds."""
    graph = Graph()
    standing_for = {}

    def term(node):
        return standing_for.setdefault(node, BNode()) if isinstance(node, Variable) else node

    for triple in template:
        graph.add(tuple(term(node) for node in triple))
    return graph, set(standing_for.values())


@cache
def shapes_less_the_selector_and_the_severity_a_bridge_supplies():
    """A finding whose query constructs no selector is about the record itself, and the selector one
    does construct is the refinement a Bridge moves under the record's. A finding whose query
    constructs no severity takes the one its gap concept declares."""
    shapes = Graph().parse(SHAPES, format="turtle")
    refinement = URIRef(f"{SHAPES.as_uri()}#RefinedSelector")
    for constraint in shapes.subjects(SH.path, OA.hasSelector):
        shapes.remove((constraint, SH.minCount, None))
        shapes.remove((constraint, SH.node, None))
        shapes.add((constraint, SH.node, refinement))
    for constraint in shapes.subjects(SH.path, SH.resultSeverity):
        shapes.remove((constraint, SH.minCount, None))
    return shapes


def selectors_of_the_wrong_kind(name, template, json):
    typed = {
        (triple[0], triple[2])
        for triple in template
        if triple[1] == RDF.type and triple[2] in (OA.XPathSelector, OA.FragmentSelector)
    }
    wanted = OA.FragmentSelector if json else OA.XPathSelector
    wrong = {kind for _, kind in typed if kind != wanted}
    if wrong:
        yield (
            f"{name} constructs a selector typed {listed(wrong)}, where a finding about "
            f"{'a JSON' if json else 'an XML'} document selects by {'oa:FragmentSelector' if json else 'oa:XPathSelector'}"
        )
    pointers = {selector for selector, kind in typed if kind == OA.FragmentSelector}
    if json and any(URIRef(RFC_6901) not in constructed(template, pointer, DCTERMS.conformsTo) for pointer in pointers):
        yield (
            f"{name} constructs an oa:FragmentSelector whose dcterms:conformsTo is not <{RFC_6901}>, "
            "where a finding about a JSON document selects by a JSON Pointer"
        )


def malformed(crate):
    gaps = gaps_of(crate)
    json = syntax_of(crate) == "json"
    for query in sorted(crate.graph.objects(crate.root, BRIDGE.findingsQuery)):
        name = file_name_of(query)
        path = crate.file_at(query)
        if path is None:
            continue
        try:
            parsed = prepareQuery(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if parsed.algebra.name != "ConstructQuery":
            continue
        template = parsed.algebra.get("template") or ()
        targeted = dict(targets_of(template))
        if not targeted:
            yield (
                f"{name} constructs no oa:Annotation, "
                "where a bridge:findingsQuery's findings are the annotations it constructs"
            )
            continue
        if any(
            not any(BRIDGE.thisRecord in constructed(template, target, OA.hasSource) for target in targets)
            for targets in targeted.values()
        ):
            yield (
                f"{name} constructs a finding that targets no [ oa:hasSource bridge:thisRecord ], "
                "the document each finding it produces is read from"
            )
        annotated = {annotation for annotation in targeted if isinstance(annotation, Variable)}
        if annotated:
            yield (
                f"{name} constructs {listed(annotated)} as an oa:Annotation, where a finding is a blank node "
                "written for that one finding: a variable is bound to a node the lift already holds, so two "
                "solutions binding it alike stand every finding of both on one node"
            )
        for body in sorted({triple[2] for triple in template if triple[1] == OA.hasBody}):
            if isinstance(body, URIRef) and body not in gaps:
                yield (
                    f"{name} constructs {body} as a finding's body, where a body a findings query "
                    "constructs as a constant is a gap of the adapter's bridge:gapScheme"
                )
        yield from selectors_of_the_wrong_kind(name, template, json)
        shapes = shapes_less_the_selector_and_the_severity_a_bridge_supplies()
        constructed_graph, standing_for = constructs(template)
        for message in unmet(constructed_graph, shapes, standing_for):
            yield f"{name}: {message}"
        every = [(annotation, target) for annotation, targets in targeted.items() for target in targets]
        named = {target for _, target in every if not isinstance(target, (BNode, Variable))}
        if named:
            yield (
                f"{name} targets {listed(named)}, where a finding's oa:hasTarget is a blank node written "
                "for that one finding: one name is one node for every finding the query produces, and "
                "which selector on it belongs to which finding is then unrecoverable"
            )
        bound = {target for _, target in every if isinstance(target, Variable)}
        if bound:
            yield (
                f"{name} targets {listed(bound)}, where a finding's oa:hasTarget is a blank node written "
                "for that one finding: a variable is bound to a node the lift already holds, so two "
                "solutions binding it alike stand two findings on one node, and which selector on it "
                "belongs to which finding is then unrecoverable"
            )
        holders = {}
        for annotation, target in every:
            holders.setdefault(target, set()).add(annotation)
        shared = {
            target for target, annotations in holders.items() if isinstance(target, BNode) and len(annotations) > 1
        }
        if shared:
            yield (
                f"{name} targets {listed(shared)} from more than one finding, where a finding's "
                "oa:hasTarget is a blank node written for that one finding: CONSTRUCT gives one blank "
                "node of the template one node per solution, and which selector on it belongs to which "
                "finding is then unrecoverable"
            )


@requirement(name="Findings queries")
class FindingsQueries(PyFunctionCheck):
    """Every findings query constructs findings of the form a Bridge reads."""

    @check(name="every findings query constructs findings of that form")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, malformed)
