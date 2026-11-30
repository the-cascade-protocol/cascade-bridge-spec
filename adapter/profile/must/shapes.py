import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pyshacl import validate as shacl_validate
from rdflib.namespace import RDF, SH
from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _findings import SHAPES, named, report_findings, shapes_of


def violations(crate):
    _, report, _ = shacl_validate(
        crate.graph,
        shacl_graph=shapes_of(SHAPES),
        advanced=True,
        inplace=False,
    )
    for found in report.subjects(RDF.type, SH.ValidationResult):
        if report.value(found, SH.sourceConstraintComponent) == SH.NodeConstraintComponent:
            continue  # the shape named by sh:node reports its own result
        path = report.value(found, SH.resultPath)
        message = str(report.value(found, SH.resultMessage) or "").strip()
        yield f"{named(report.value(found, SH.focusNode), crate.graph)}: {path or '-'}: {message}"


@requirement(name="Cascade Bridge shapes")
class Shapes(PyFunctionCheck):
    """The crate and the test manifest, as one graph, conform to the shapes."""

    @check(name="the crate and the test manifest conform to the shapes")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, violations)
