from rdflib import URIRef
from rdflib.namespace import RDF

import shapes
from _terms import BRIDGE, MF


def an_identity_relation_test(crate):
    return next(crate.graph.subjects(RDF.type, BRIDGE.IdentityRelationTest))


class TestTheCrateAndItsTestManifestAsOneGraph:
    """The crate and its test manifest as one graph · adapter/profile/must/shapes.py, shapes/bridge.shapes.ttl

    The test manifest lists an adapter's cases: conversions of an input, each held to the expected graph and findings it names,
    and identity relation tests over several conversions. The shapes are checked over the crate and the manifest
    together, since each names things in the other.
    """

    class TestGivenACrateOrManifestAtFaultInOneWay:
        def test_reports_a_manifest_that_does_not_point_back_at_the_adapter(self, crate):
            crate.graph.remove((crate.manifest_iri, BRIDGE.adapter, None))
            assert "whose bridge:adapter is this adapter" in "\n".join(shapes.violations(crate))

        def test_reports_an_identity_relation_test_carrying_one_conversion(self, crate):
            action = crate.graph.value(an_identity_relation_test(crate), MF.action)
            crate.graph.remove((action, BRIDGE.conversion, next(crate.graph.objects(action, BRIDGE.conversion))))
            assert "exactly two bridge:conversion" in "\n".join(shapes.violations(crate))

        def test_reports_a_conversion_naming_an_envelope_the_adapter_does_not_list(self, crate):
            action = crate.graph.value(an_identity_relation_test(crate), MF.action)
            conversion = next(crate.graph.objects(action, BRIDGE.conversion))
            crate.graph.set((conversion, BRIDGE.envelope, crate.root))
            assert "one the manifest's adapter lists" in "\n".join(shapes.violations(crate))

        def test_reports_a_test_listing_a_check_no_bridge_fails_an_entry_by(self, crate):
            test = next(crate.graph.subjects(RDF.type, BRIDGE.IsomorphicConversionTest))
            crate.graph.add((test, BRIDGE.expectedFailedCheck, URIRef("https://example.org/a-check-of-another-rule")))
            assert "bridge:expectedFailedCheck" in "\n".join(shapes.violations(crate))
