import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _findings import report_findings
from _terms import BRIDGE


def faulty(crate):
    names = set(crate.graph.predicates(crate.root))
    if BRIDGE.findingsQuery in names and BRIDGE.gapScheme not in names:
        yield (
            "the adapter names a bridge:findingsQuery and no bridge:gapScheme, the one file of "
            "skos:Concepts the bodies a findings query constructs are gaps of"
        )


@requirement(name="Gap scheme")
class GapScheme(PyFunctionCheck):
    """An adapter naming a findings query names a gap scheme."""

    @check(name="an adapter naming a findings query names a gap scheme")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, faulty)
