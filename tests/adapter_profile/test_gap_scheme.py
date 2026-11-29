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
    in_scheme="skos:inScheme ex:gaps",
    broader="skos:broader bridge:noPredicate",
    closed_by=None,
    severity=None,
    see_also=None,
):
    written = ["ex:no-term-for-a-free-text-note a skos:Concept"]
    written += [statement for statement in (label, in_scheme, broader) if statement is not None]
    if closed_by is not None:
        written.append(f"bridge:closedBy {closed_by}")
    if see_also is not None:
        written.append(f"rdfs:seeAlso {see_also}")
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

        def test_reports_a_gap_whose_see_also_is_not_a_github_issue_or_pull_request_address(self, package):
            said = said_about(
                package, see_also="<https://gitlab.com/the-cascade-protocol/cascade-bridge-spec/issues/188>"
            )
            assert THE_GAP in said
            assert "rdfs:seeAlso" in said

        def test_reports_an_adapter_that_names_a_findings_query_and_no_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert "names a bridge:findingsQuery and no bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

        def test_reports_an_adapter_that_names_more_than_one_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            for named in (f"{THE_SCHEME}", "https://example.org/synthetic-adapter/v2#gaps"):
                crate.graph.add((crate.root, BRIDGE.gapScheme, URIRef(named)))
            assert "names more than one bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

        def test_reports_a_gap_scheme_that_is_not_a_file_in_the_package(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            crate.graph.add((crate.root, BRIDGE.gapScheme, URIRef(THE_SCHEME)))
            assert "which is not a file in this package" in "\n".join(gap_scheme.faulty(crate))

        def test_reports_a_gap_scheme_that_does_not_parse_as_turtle(self, package):
            package.write(GAP_SCHEME, "ex:gaps a skos:ConceptScheme .\n")
            assert "does not parse as Turtle" in "\n".join(gap_scheme.faulty(package.crate))

        def test_reports_a_gap_scheme_file_carrying_no_concept_scheme(self, package):
            package.write(GAP_SCHEME, A_SCHEME_FILE_NAMING_NO_CONCEPT_SCHEME)
            assert "carries 0 skos:ConceptSchemes" in "\n".join(gap_scheme.faulty(package.crate))

        def test_reports_a_gap_carrying_no_preferred_label(self, package):
            assert f"{THE_GAP} carries exactly one skos:prefLabel" in said_about(package, label=None)

        def test_reports_a_gap_that_names_no_scheme(self, package):
            assert f"{THE_GAP} carries exactly one skos:inScheme" in said_about(package, in_scheme=None)

        def test_reports_a_gap_that_is_not_skos_broader_exactly_one_kind_a_gap_may_name(self, package):
            assert f"{THE_GAP} is skos:broader exactly one of" in said_about(package, broader=None)

        def test_reports_a_closing_term_that_is_a_literal(self, package):
            assert f"{THE_GAP} names at most one bridge:closedBy" in said_about(
                package, closed_by='"cascade:onsetDate"'
            )

    class TestGivenAGapSchemeThatConforms:
        def test_reports_nothing_for_an_adapter_that_names_neither_a_findings_query_nor_a_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.findingsQuery, None))
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert not list(gap_scheme.faulty(crate))

        def test_reports_nothing_for_a_gap_carrying_a_label_its_scheme_one_kind_a_closing_term_and_an_issue_address(
            self, package
        ):
            assert not said_about(
                package,
                closed_by="<https://ns.cascadeprotocol.org/cascade#onsetDate>",
                see_also="<https://github.com/the-cascade-protocol/cascade-bridge-spec/issues/188>",
            )
