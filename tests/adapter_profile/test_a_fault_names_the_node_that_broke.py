from _findings import SHAPES
from adapter_profile_world import unmet_over

PREFIXES = """@prefix bridge:  <https://ns.cascadeprotocol.org/bridge/v1-draft#> .
@prefix ex:      <https://example.org/synthetic-adapter/v1#> .
"""


def faults_over(turtle):
    return unmet_over(PREFIXES + turtle, SHAPES)


THE_FIRST_RECORD = "/ExampleRecordSet/ExampleRecord[1]"
THE_SECOND_RECORD = "/ExampleRecordSet/ExampleRecord[2]"

TWO_ALIKE_FINDINGS_WHOSE_TARGETS_NAME_NO_SOURCE = f"""
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix sh:  <http://www.w3.org/ns/shacl#> .
@prefix oa:  <http://www.w3.org/ns/oa#> .

[] a oa:Annotation ;
  oa:hasTarget [
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "{THE_FIRST_RECORD}" ]
  ] ;
  oa:hasBody ex:no-term-for-a-free-text-note ;
  oa:motivatedBy oa:classifying ;
  sh:resultSeverity sh:Info .

[] a oa:Annotation ;
  oa:hasTarget [
    oa:hasSelector [ a oa:XPathSelector ; rdf:value "{THE_SECOND_RECORD}" ]
  ] ;
  oa:hasBody ex:no-term-for-a-free-text-note ;
  oa:motivatedBy oa:classifying ;
  sh:resultSeverity sh:Info .
"""

A_TARGET_NAMES_ONE_SOURCE = "A finding's target names exactly one oa:hasSource by IRI"


class TestFaultsThatNameTheNodeThatBroke:
    """Faults that name the node that broke · adapter/profile/_findings.py

    A fault is one line of a failing run: the sentence of the shape that was broken and the node that broke it. Two
    nodes breaking one shape are two faults, each telling its own node.
    """

    class TestGivenAFaultFoundThroughANestedShape:
        def test_names_the_nested_node_that_broke_it(self):
            faults = faults_over(TWO_ALIKE_FINDINGS_WHOSE_TARGETS_NAME_NO_SOURCE)

            assert len(faults) == 2, faults
            assert all(A_TARGET_NAMES_ONE_SOURCE in fault for fault in faults), faults
            named = [
                [record for record in (THE_FIRST_RECORD, THE_SECOND_RECORD) if record in fault] for fault in faults
            ]
            assert sorted(named) == [[THE_FIRST_RECORD], [THE_SECOND_RECORD]], faults
