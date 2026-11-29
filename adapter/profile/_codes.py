from rdflib import Graph
from rdflib.namespace import RDF, SKOS

from _terms import BRIDGE


def scheme_named_by(crate):
    """The graph of the one gap scheme the adapter names, empty where it names none a Bridge could read."""
    named = list(crate.graph.objects(crate.root, BRIDGE.gapScheme))
    path = crate.file_at(named[0]) if len(named) == 1 else None
    graph = Graph()
    if path is None:
        return graph
    try:
        graph.parse(path, format="turtle")
    except Exception:
        return Graph()
    return graph


def gaps_of(crate):
    return set(scheme_named_by(crate).subjects(RDF.type, SKOS.Concept))
