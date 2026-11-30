import pytest
from rdflib import BNode, URIRef
from rdflib.namespace import RDF

import shapes
from _terms import BRIDGE, MF


class TestTheCrateAndItsTestManifestAsOneGraph:
    """The crate and its test manifest as one graph · adapter/profile/must/shapes.py, shapes/bridge.shapes.ttl

    The test manifest lists an adapter's cases: conversions of an input, each held to the expected graph and findings it
    names. A Bridge reads only the names it knows, so a case can silently compare less than it says; the shapes refuse
    the ways it does.
    """

    class TestGivenACaseThatSilentlyComparesLessThanItSays:
        def test_reports_a_conversion_result_naming_something_a_bridge_does_not_read(self, crate):
            test = next(crate.graph.subjects(RDF.type, BRIDGE.IsomorphicConversionTest))
            result = crate.graph.value(test, MF.result)
            crate.graph.add((result, BRIDGE.expectedGrph, URIRef("https://example.org/expected.ttl")))
            assert "and nothing else" in "\n".join(shapes.violations(crate))

        @pytest.mark.parametrize("predicate", [MF.result, MF.action], ids=["mf:result", "mf:action"])
        def test_reports_a_conversion_test_that_states_a_second_value(self, crate, predicate):
            test = next(crate.graph.subjects(RDF.type, BRIDGE.IsomorphicConversionTest))
            crate.graph.add((test, predicate, BNode()))
            assert "at most one" in "\n".join(shapes.violations(crate))

        def test_reports_a_result_on_an_input_only_test(self, crate):
            test = next(crate.graph.subjects(RDF.type, BRIDGE.InputOnlyTest))
            crate.graph.add((test, MF.result, BNode()))
            assert "has no mf:result" in "\n".join(shapes.violations(crate))
