import facts

FACTS = "fixtures/facts/example-registry.ttl"


def said(crate):
    return "\n".join(facts.faulty(crate))


SCOPED = """@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .
@prefix pav:    <http://purl.org/pav/> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix cascade: <https://ns.cascadeprotocol.org/cascade#> .

bridge:thisDocument
  cascade:serverBaseUrl "https://fhir.example.org/r4" ;
  pav:retrievedOn "2026-09-01T10:00:00Z"^^xsd:dateTime ;
  %s .
"""


class TestFactsSuppliedWithAnInput:
    """Facts supplied with an input · adapter/profile/must/facts.py, shapes/facts.shapes.ttl

    A test may supply facts about its input document that the document cannot state itself: who it is attributed to, the
    act that generated it, the server it came from. The file is held to the facts a Bridge reads and to nothing a Bridge
    computes.
    """

    class TestGivenFactsABridgeReads:
        """given facts a Bridge reads"""

        def test_reports_nothing_for_the_scope_a_fetch_states_of_its_document(self, package):
            """reports nothing for the scope a fetch states of its document"""
            package.write(
                FACTS,
                SCOPED
                % """cascade:answeredAsOf "2026-08-31T00:00:00Z"^^xsd:dateTime ;
  cascade:answersForRecordClass cascade:Condition, cascade:Observation ;
  cascade:refusedForRecordClass cascade:Procedure""",
            )
            assert not said(package.crate)

    class TestGivenFactsAtFaultInOneWay:
        def test_reports_a_fact_a_bridge_computes_supplied_with_the_document(self, package):
            package.edit(
                FACTS,
                "  cascade:sourceFormatVersion",
                '  bridge:sha256 "ni:///sha-256;supplied" ;\n  cascade:sourceFormatVersion',
            )
            assert "bridge:sha256" in said(package.crate)

        def test_reports_a_role_stated_on_an_attribution_of_the_document(self, package):
            package.write(
                FACTS,
                """@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .
@prefix prov:   <http://www.w3.org/ns/prov#> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix cascade: <https://ns.cascadeprotocol.org/cascade#> .

bridge:thisDocument prov:qualifiedAttribution
  [ prov:agent [ rdfs:label "Example Records Registry" ] ; prov:hadRole cascade:AuthorRole ] .
""",
            )
            assert "never on a prov:qualifiedAttribution" in said(package.crate)

        def test_reports_a_fact_stated_of_a_misspelled_document(self, package):
            package.edit(FACTS, "bridge:thisDocument\n", "bridge:thisDocumnet\n")
            assert "v1-draft#thisDocumnet is none of them" in said(package.crate)

        def test_reports_an_author_the_document_is_not_attributed_to(self, package):
            package.edit(FACTS, "  prov:wasAttributedTo _:registry ;\n", "")
            assert "is not attributed" in said(package.crate)

        def test_reports_a_generating_act_with_no_association(self, package):
            package.write(
                FACTS,
                """@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix prov:   <http://www.w3.org/ns/prov#> .

bridge:thisDocument prov:wasGeneratedBy [] .
""",
            )
            assert "at least one prov:qualifiedAssociation" in said(package.crate)
