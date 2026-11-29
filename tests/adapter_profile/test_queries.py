import queries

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


def said_of(package):
    return chr(10).join(queries.malformed(package.crate))


def findings_query(template):
    return f"{PREFIXES}\nCONSTRUCT {{\n{template}\n}}\n{WHERE}"


A_FINDINGS_QUERY_TARGETING_THE_RECORD_BY_NAME = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget bridge:thisRecord ;
    oa:hasBody [ a oa:TextualBody ; rdf:value "no term for a free-text note" ] ;
    sh:resultSeverity sh:Info .
  bridge:thisRecord oa:hasSource bridge:thisRecord ;
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ] .""")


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


A_FINDINGS_QUERY_CONSTRUCTING_A_CONSTANT_BODY_OUTSIDE_THE_SCHEME = findings_query("""  [] a oa:Annotation ;
    oa:hasTarget [
      oa:hasSource bridge:thisRecord ;
      oa:hasSelector [ a oa:XPathSelector ; rdf:value "Note" ]
    ] ;
    oa:hasBody ex:a-gap-the-scheme-does-not-hold ;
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

    class TestGivenAFindingsQuery:
        def test_reports_a_findings_query_constructing_no_bridge_thisrecord(self, package):
            package.edit(FINDINGS_QUERY, "oa:hasSource bridge:thisRecord", "oa:hasSource bridge:thisrecord")
            assert "targets no [ oa:hasSource bridge:thisRecord ]" in said_of(package)

        def test_reports_a_findings_query_constructing_no_annotation(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_NO_ANNOTATION)
            assert "constructs no oa:Annotation" in said_of(package)

        def test_reports_a_findings_query_targeting_a_name_rather_than_a_blank_node(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_TARGETING_THE_RECORD_BY_NAME)
            assert "one name is one node for every finding the query produces" in said_of(package)

        def test_reports_a_findings_query_giving_two_findings_one_labelled_blank_node_as_their_target(self, package):
            package.write(FINDINGS_QUERY, TWO_FINDINGS_SHARING_ONE_TARGET)
            assert "targets _:t from more than one finding" in said_of(package)

        def test_reports_a_findings_query_targeting_a_variable_as_a_node_the_lift_already_holds(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_TARGETING_A_VARIABLE)
            assert "targets ?note" in said_of(package)

        def test_reports_a_findings_query_binding_the_annotation_to_a_variable(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_BINDING_THE_ANNOTATION_TO_A_VARIABLE)
            assert "?note as an oa:Annotation" in said_of(package)

        def test_reports_a_findings_query_constructing_a_constant_body_outside_the_adapters_gap_scheme(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_CONSTANT_BODY_OUTSIDE_THE_SCHEME)
            assert "#a-gap-the-scheme-does-not-hold as a finding's body" in said_of(package)

        def test_reports_a_findings_query_constructing_a_finding_with_no_body(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_FINDING_WITH_NO_BODY)
            assert "A finding carries exactly one oa:hasBody" in said_of(package)

        def test_reports_a_findings_query_constructing_a_selector_that_is_itself_refined(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_SELECTOR_THAT_IS_ITSELF_REFINED)
            assert "A selector refining a record's selector is refined no further" in said_of(package)

        def test_reports_nothing_for_a_findings_query_constructing_a_finding_with_no_severity(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_CONSTRUCTING_A_FINDING_WITH_NO_SEVERITY)
            assert not said_of(package)

        def test_reports_nothing_for_a_findings_query_constructing_no_selector(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_WHOSE_FINDING_IS_ABOUT_THE_RECORD_ITSELF)
            assert not said_of(package)

        def test_holds_a_findings_query_to_nothing_a_variable_binds(self, package):
            package.write(FINDINGS_QUERY, A_FINDINGS_QUERY_WHOSE_BODY_SEVERITY_AND_XPATH_ARE_BOUND)
            assert not said_of(package)
