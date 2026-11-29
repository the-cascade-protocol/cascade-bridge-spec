import queries
from _terms import BRIDGE

FINDINGS_QUERY = "in/example-findings.rq"

PREFIXES = """PREFIX rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX sh:     <http://www.w3.org/ns/shacl#>
PREFIX oa:     <http://www.w3.org/ns/oa#>
PREFIX fx:     <http://sparql.xyz/facade-x/ns/>
PREFIX xyz:    <http://sparql.xyz/facade-x/data/>
PREFIX bridge: <https://ns.cascadeprotocol.org/bridge/v1-draft#>
PREFIX ex:     <https://example.org/synthetic-adapter/v1#>
"""

WHERE = """WHERE {
  ?record a fx:root, xyz:ExampleRecord ;
    ?slot ?note .
  ?note a xyz:Note .
}
"""


def findings_query(template):
    return f"{PREFIXES}\nCONSTRUCT {{\n{template}\n}}\n{WHERE}"


A_FINDINGS_QUERY_NAMING_THIS_RECORD_OUTSIDE_ITS_TARGETS_SOURCE = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource <https://example.org/a-document-this-record-was-not-read-from> ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody [ a oa:TextualBody ; rdf:value bridge:thisRecord ] ;
    sh:resultSeverity sh:Info .""")


A_FINDINGS_QUERY_TARGETING_THE_RECORD_BY_NAME = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget bridge:thisRecord ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity sh:Info .
  bridge:thisRecord oa:hasSource bridge:thisRecord ;
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] .""")


A_FINDINGS_QUERY_SOURCING_THIS_RECORD_OUTSIDE_EVERY_TARGET = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [ oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] ] ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity sh:Info .
  [] oa:hasSource bridge:thisRecord .""")


A_FINDINGS_QUERY_CONSTRUCTING_NO_ANNOTATION = findings_query("""  [] oa:hasSource bridge:thisRecord ;
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] .""")


TWO_FINDINGS_SHARING_ONE_TARGET = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget _:t ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity sh:Info .
  [] a oa:Annotation ;
    oa:hasTarget _:t ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "a second note" ] ;
    sh:resultSeverity sh:Info .
  _:t oa:hasSource bridge:thisRecord ;
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] .""")


A_FINDINGS_QUERY_TARGETING_A_VARIABLE = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget ?note ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity sh:Info .
  ?note oa:hasSource bridge:thisRecord ;
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] .""")


TWO_FINDINGS_EACH_WITH_A_TARGET_OF_ITS_OWN = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .
  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Label" ]
    ] ;
    oa:hasBody ex:a-status-outside-the-set-the-vocabulary-fixes ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .""")


A_FINDINGS_QUERY_CONSTRUCTING_A_FINDING_WITH_NO_BODY = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .""")

A_FINDINGS_QUERY_CONSTRUCTING_A_FINDING_WITH_NO_SEVERITY = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying .""")

A_FINDINGS_QUERY_CONSTRUCTING_TWO_SEVERITIES = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info, sh:Warning .""")

A_FINDINGS_QUERY_CONSTRUCTING_A_SEVERITY_OUTSIDE_THE_SCALE = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity <https://example.org/catastrophe> .""")

A_FINDINGS_QUERY_GIVING_ONE_TARGET_TWO_SELECTORS = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Label" ]
    ] ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity sh:Info .""")


A_FINDINGS_QUERY_BINDING_THE_ANNOTATION_TO_A_VARIABLE = findings_query("""  ?note a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .""")

A_FINDINGS_QUERY_WHOSE_BODY_SEVERITY_AND_XPATH_ARE_BOUND = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector ?selector
    ] ;
    oa:hasBody ?gap ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity ?severity .
  ?selector a oa:XPathSelector ; rdf:value ?xpath .""")


A_FINDINGS_QUERY_WHOSE_FINDING_IS_ABOUT_THE_RECORD_ITSELF = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [ oa:hasSource bridge:thisRecord ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Warning .""")


A_FINDINGS_QUERY_CONSTRUCTING_A_SELECTOR_THAT_IS_ITSELF_REFINED = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [
        a oa:XPathSelector ;
        rdf:value "Note" ;
        oa:refinedBy [ a oa:XPathSelector ; rdf:value "@kind" ]
      ]
    ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Warning .""")


A_FINDINGS_QUERY_CONSTRUCTING_A_GAP_OF_THE_ADAPTERS_SCHEME = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:no-term-for-a-free-text-note ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .""")

A_FINDINGS_QUERY_CONSTRUCTING_A_CONSTANT_BODY_OUTSIDE_THE_SCHEME = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:a-gap-the-scheme-does-not-hold ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .""")

A_FINDINGS_QUERY_WHOSE_BODY_IS_BOUND_TO_A_VARIABLE = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ?gap ;
    oa:motivatedBy oa:classifying ;
    sh:resultSeverity sh:Info .""")


class TestFindingsQueriesAnAdapterNames:
    """Findings queries an adapter names · adapter/profile/must/queries.py

    A findings query constructs findings about `bridge:thisRecord`. It is held to what a Bridge reads in a finding
    without running the query, so a template no input reaches is held too; a Bridge refuses a query it cannot parse or
    that is not a CONSTRUCT when it prepares the adapter.
    """

    class TestGivenAQueryAnAdapterNames:
        def test_reports_nothing_for_the_committed_findings_queries(self, crate):
            assert not list(queries.malformed(crate))

        def test_reports_nothing_when_the_adapter_names_no_query(self, crate):
            for term in (BRIDGE.mapping, BRIDGE.findingsQuery, BRIDGE.detectQuery):
                crate.graph.remove((crate.root, term, None))
            assert not list(queries.malformed(crate))

    class TestGivenAFindingsQuery:
        def test_reports_nothing_for_a_findings_query_that_is_not_a_construct(self, package):
            """reports nothing for a findings query that is not a CONSTRUCT, which a Bridge refuses to prepare"""
            package.write(FINDINGS_QUERY, "ASK { ?record ?slot ?note }\n")
            assert not list(queries.malformed(package.crate))

        def test_reports_a_findings_query_constructing_no_bridge_thisrecord(self, package):
            """reports a findings query constructing no `bridge:thisRecord`"""
            package.edit(FINDINGS_QUERY, "oa:hasSource bridge:thisRecord", "oa:hasSource bridge:thisrecord")
            assert "constructs a finding that targets no [ oa:hasSource bridge:thisRecord ]" in "\n".join(
                queries.malformed(package.crate)
            )

        def test_reports_a_findings_query_naming_bridge_thisrecord_outside_its_targets_source(self, package):
            """reports a findings query naming `bridge:thisRecord` outside its target's source"""
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_NAMING_THIS_RECORD_OUTSIDE_ITS_TARGETS_SOURCE)
            assert "constructs a finding that targets no [ oa:hasSource bridge:thisRecord ]" in "\n".join(
                queries.malformed(package.crate)
            )

        def test_reports_a_findings_query_sourcing_bridge_thisrecord_outside_every_target(self, package):
            """reports a findings query sourcing `bridge:thisRecord` outside every target"""
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_SOURCING_THIS_RECORD_OUTSIDE_EVERY_TARGET)
            assert "constructs a finding that targets no [ oa:hasSource bridge:thisRecord ]" in "\n".join(
                queries.malformed(package.crate)
            )

        def test_reports_a_findings_query_constructing_no_annotation(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_NO_ANNOTATION)
            assert "constructs no oa:Annotation" in "\n".join(queries.malformed(package.crate))

        def test_reports_a_findings_query_targeting_a_name_rather_than_a_blank_node(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_TARGETING_THE_RECORD_BY_NAME)
            assert (
                "targets <https://ns.cascadeprotocol.org/bridge/v1-draft#thisRecord>, where a finding's oa:hasTarget "
                "is a blank node written for that one finding: one name is one node for every finding the query produces"
            ) in "\n".join(queries.malformed(package.crate))

        def test_reports_a_findings_query_giving_two_findings_one_labelled_blank_node_as_their_target(self, package):
            package.write(FINDINGS_QUERY, TWO_FINDINGS_SHARING_ONE_TARGET)
            assert (
                "targets _:t from more than one finding, where a finding's oa:hasTarget is a blank node written "
                "for that one finding"
            ) in "\n".join(queries.malformed(package.crate))

        def test_reports_a_findings_query_targeting_a_variable_as_a_node_the_lift_already_holds(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_TARGETING_A_VARIABLE)
            messages = "\n".join(queries.malformed(package.crate))
            assert (
                "targets ?note, where a finding's oa:hasTarget is a blank node written for that one finding: "
                "a variable is bound to a node the lift already holds"
            ) in messages
            assert "one name is one node" not in messages

        def test_reports_nothing_for_two_findings_each_targeting_a_blank_node_of_its_own(self, package):
            package.write(FINDINGS_QUERY, TWO_FINDINGS_EACH_WITH_A_TARGET_OF_ITS_OWN)
            assert not list(queries.malformed(package.crate))

        def test_reports_a_findings_query_constructing_a_finding_with_no_body(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_FINDING_WITH_NO_BODY)
            assert (
                "A finding carries exactly one oa:hasBody, an IRI: the code the finding is an instance of, never a sentence."
            ) in "\n".join(queries.malformed(package.crate))

        def test_reports_nothing_for_a_findings_query_constructing_a_finding_with_no_severity(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_FINDING_WITH_NO_SEVERITY)
            assert not list(queries.malformed(package.crate))

        def test_reports_a_findings_query_constructing_two_severities(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_TWO_SEVERITIES)
            assert (
                "A finding carries exactly one sh:resultSeverity, one of sh:Info, sh:Warning, sh:Violation."
                in "\n".join(queries.malformed(package.crate))
            )

        def test_reports_a_findings_query_constructing_a_severity_outside_the_scale(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_SEVERITY_OUTSIDE_THE_SCALE)
            assert (
                "A finding carries exactly one sh:resultSeverity, one of sh:Info, sh:Warning, sh:Violation."
                in "\n".join(queries.malformed(package.crate))
            )

        def test_reports_a_findings_query_giving_one_target_two_selectors(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_GIVING_ONE_TARGET_TWO_SELECTORS)
            assert "A finding's target carries exactly one oa:hasSelector, the record's selector." in "\n".join(
                queries.malformed(package.crate)
            )

        def test_reports_a_findings_query_binding_the_annotation_to_a_variable(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_BINDING_THE_ANNOTATION_TO_A_VARIABLE)
            said = list(queries.malformed(package.crate))
            assert len(said) == 1
            assert "?note as an oa:Annotation, where a finding is a blank node written for that one finding" in said[0]

        def test_holds_a_findings_query_to_nothing_a_variable_binds(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_WHOSE_BODY_SEVERITY_AND_XPATH_ARE_BOUND)
            assert not list(queries.malformed(package.crate))

        def test_reports_nothing_for_a_findings_query_constructing_no_selector(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_WHOSE_FINDING_IS_ABOUT_THE_RECORD_ITSELF)
            assert not list(queries.malformed(package.crate))

        def test_reports_a_findings_query_constructing_a_selector_that_is_itself_refined(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_SELECTOR_THAT_IS_ITSELF_REFINED)
            said = list(queries.malformed(package.crate))
            assert [
                fault
                for fault in said
                if fault.startswith("example-findings.rq: ")
                and "https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note" in fault
                and fault.endswith(": A selector refining a record's selector is refined no further.")
            ], said

        def test_reports_a_findings_query_constructing_a_constant_body_outside_the_adapters_gap_scheme(self, package):
            """reports a findings query constructing a constant body outside the adapter's gap scheme"""
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_CONSTANT_BODY_OUTSIDE_THE_SCHEME)
            assert (
                "example-findings.rq constructs https://example.org/synthetic-adapter/v1#a-gap-the-scheme-does-not-hold "
                "as a finding's body, where a body a findings query constructs as a constant is a gap of the adapter's "
                "bridge:gapScheme"
            ) in "\n".join(queries.malformed(package.crate))

        def test_reports_nothing_for_a_findings_query_constructing_a_gap_of_the_adapters_scheme(self, package):
            """reports nothing for a findings query constructing a gap of the adapter's scheme"""
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_GAP_OF_THE_ADAPTERS_SCHEME)
            assert not list(queries.malformed(package.crate))

        def test_holds_a_findings_query_to_nothing_where_the_body_it_constructs_is_bound_to_a_variable(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_WHOSE_BODY_IS_BOUND_TO_A_VARIABLE)
            assert not list(queries.malformed(package.crate))
