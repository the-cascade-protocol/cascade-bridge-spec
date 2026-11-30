import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _findings import report_findings
from _terms import BRIDGE


def refuses(crate, mapping):
    path = crate.file_at(mapping)
    return path is not None and re.search(r"bridge:gap\b", path.read_text(encoding="utf-8")) is not None


def faulty(crate):
    names = set(crate.graph.predicates(crate.root))
    if BRIDGE.gapScheme in names:
        return
    if BRIDGE.findingsQuery in names:
        yield (
            "the adapter names a bridge:findingsQuery and no bridge:gapScheme, the one file of "
            "skos:Concepts the bodies a findings query constructs are gaps of"
        )
    if any(refuses(crate, mapping) for mapping in crate.graph.objects(crate.root, BRIDGE.mapping)):
        yield (
            "the adapter names a bridge:mapping that writes bridge:gap and no bridge:gapScheme, the one "
            "file of skos:Concepts a refusal's bridge:gap is a gap of"
        )


@requirement(name="Gap scheme")
class GapScheme(PyFunctionCheck):
    """An adapter naming a findings query or a refusing mapping names a gap scheme."""

    @check(name="an adapter naming a findings query or a refusing mapping names a gap scheme")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, faulty)
