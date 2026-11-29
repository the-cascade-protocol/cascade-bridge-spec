from rdflib import URIRef

import gap_scheme
from _terms import BRIDGE

GAP_SCHEME = "vocab/example-gaps.ttl"

PREFIXES = """@prefix skos:   <http://www.w3.org/2004/02/skos/core#> .
@prefix sh:     <http://www.w3.org/ns/shacl#> .
@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix cascade: <https://ns.cascadeprotocol.org/cascade#> .
@prefix ex:     <https://example.org/synthetic-adapter/v1#> .

ex:gaps a skos:ConceptScheme .
"""

THE_GAP = "https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note"
THE_SCHEME = "https://example.org/synthetic-adapter/v1#gaps"


def scheme_of_one_gap(
    label='skos:prefLabel "no term for a free-text note"',
    broader="skos:broader bridge:noPredicate",
    severity=None,
):
    written = ["ex:no-term-for-a-free-text-note a skos:Concept", "skos:inScheme ex:gaps"]
    written += [statement for statement in (label, broader) if statement is not None]
    if severity is not None:
        written.append(f"sh:resultSeverity {severity}")
    return PREFIXES + "\n" + " ;\n  ".join(written) + " .\n"


def said_about(package, **gap):
    package.write(GAP_SCHEME, scheme_of_one_gap(**gap))
    return "\n".join(gap_scheme.faulty(package.crate))


A_SCHEME_FILE_NAMING_NO_CONCEPT_SCHEME = """@prefix skos:   <http://www.w3.org/2004/02/skos/core#> .
@prefix bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix ex:     <https://example.org/synthetic-adapter/v1#> .

ex:no-term-for-a-free-text-note a skos:Concept ;
  skos:prefLabel "no term for a free-text note" ;
  skos:inScheme ex:gaps ;
  skos:broader bridge:noPredicate .
"""


class TestAnAdaptersGapScheme:
    """An adapter's gap scheme · adapter/profile/must/gap_scheme.py, shapes/gap-scheme.shapes.ttl

    A gap is a named reason that something in the source is not carried into the Cascade vocabulary. An adapter that
    reports findings keeps its gaps in one SKOS concept scheme, each under one of the kinds the specification names.
    """

    class TestGivenAGapSchemeAtFaultInOneWay:
        def test_reports_a_gap_declaring_two_severities(self, package):
            said = said_about(package, severity="sh:Warning, sh:Violation")
            assert THE_GAP in said
            assert "sh:resultSeverity" in said

        def test_reports_an_adapter_that_names_a_findings_query_and_no_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert "names a bridge:findingsQuery and no bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

        def test_reports_an_adapter_that_names_more_than_one_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            for named in (f"{THE_SCHEME}", "https://example.org/synthetic-adapter/v2#gaps"):
                crate.graph.add((crate.root, BRIDGE.gapScheme, URIRef(named)))
            assert "names more than one bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

        def test_reports_a_gap_scheme_file_carrying_no_concept_scheme(self, package):
            package.write(GAP_SCHEME, A_SCHEME_FILE_NAMING_NO_CONCEPT_SCHEME)
            assert "carries 0 skos:ConceptSchemes" in "\n".join(gap_scheme.faulty(package.crate))

        def test_reports_a_gap_carrying_no_preferred_label(self, package):
            assert f"{THE_GAP} carries exactly one skos:prefLabel" in said_about(package, label=None)

        def test_reports_a_gap_that_is_not_skos_broader_exactly_one_kind_a_gap_may_name(self, package):
            assert f"{THE_GAP} is skos:broader exactly one of" in said_about(package, broader=None)

    class TestGivenAnAdapterNeedingNoGapScheme:
        def test_reports_nothing_for_an_adapter_that_names_neither_a_findings_query_nor_a_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.findingsQuery, None))
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert not list(gap_scheme.faulty(crate))
