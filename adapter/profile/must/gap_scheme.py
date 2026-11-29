import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, SKOS
from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _codes import KINDS_A_GAP_MAY_NAME, THE_KINDS_A_GAP_MAY_NAME
from _findings import report_findings, unmet
from _terms import BRIDGE

SHAPES = Path(__file__).resolve().parents[3] / "shapes" / "gap-scheme.shapes.ttl"


def faulty(crate):
    named = sorted(crate.graph.objects(crate.root, BRIDGE.gapScheme))
    if not named:
        if (crate.root, BRIDGE.findingsQuery, None) in crate.graph:
            yield (
                "the adapter names a bridge:findingsQuery and no bridge:gapScheme, the one file of "
                "skos:Concepts the bodies a findings query constructs are gaps of"
            )
        return
    if len(named) > 1:
        yield (
            "the adapter names more than one bridge:gapScheme, where a findings query's bodies are gaps of one scheme"
        )
        return
    path = crate.file_at(named[0])
    if path is None:
        return
    scheme = Graph().parse(path, format="turtle")
    schemes = sorted(scheme.subjects(RDF.type, SKOS.ConceptScheme))
    if len(schemes) != 1:
        yield (
            f"{path.name} carries {len(schemes)} skos:ConceptSchemes, where a gap scheme carries "
            "exactly one, the scheme every gap in it is skos:inScheme"
        )
        return
    for gap in sorted(scheme.subjects(RDF.type, SKOS.Concept)):
        if len(list(scheme.objects(gap, SKOS.prefLabel))) != 1:
            yield f"{gap} carries exactly one skos:prefLabel, the sentence a finding no longer carries"
        if list(scheme.objects(gap, SKOS.inScheme)) != schemes:
            yield (
                f"{gap} carries exactly one skos:inScheme, {schemes[0]}, the one skos:ConceptScheme {path.name} carries"
            )
        kinds = list(scheme.objects(gap, SKOS.broader))
        if len(kinds) != 1 or kinds[0] not in KINDS_A_GAP_MAY_NAME:
            yield f"{gap} is skos:broader exactly one of {THE_KINDS_A_GAP_MAY_NAME}"
        closing = list(scheme.objects(gap, BRIDGE.closedBy))
        if len(closing) > 1 or not all(isinstance(term, URIRef) for term in closing):
            yield f"{gap} names at most one bridge:closedBy, the Cascade term that would close it, by IRI"
    for message in unmet(scheme, Graph().parse(SHAPES, format="turtle")):
        yield f"{path.name}: {message}"


@requirement(name="Gap scheme")
class GapScheme(PyFunctionCheck):
    """An adapter naming a findings query names one gap scheme, and every gap in it carries a label, its scheme and one kind."""

    @check(name="the adapter names one gap scheme and every gap in it is whole")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, faulty)
