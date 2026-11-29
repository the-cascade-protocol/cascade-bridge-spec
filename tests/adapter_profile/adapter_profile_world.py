import functools
from pathlib import Path

from pyshacl import validate
from rdflib import Graph
from rdflib.namespace import RDF, SH

from _terms import BRIDGE, SCHEMA

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures" / "synthetic-adapter"
JSON_FIXTURE = ROOT / "fixtures" / "synthetic-json-adapter"
VOCABULARIES = ROOT / "fixtures" / "synthetic-vocabularies"
MUST = ROOT / "adapter" / "profile" / "must"


@functools.cache
def shapes_in(path):
    return Graph().parse(path, format="turtle")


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
