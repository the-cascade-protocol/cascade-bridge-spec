import gap_scheme
from _terms import BRIDGE


class TestAnAdaptersGapScheme:
    """An adapter's gap scheme · adapter/profile/must/gap_scheme.py, shapes/gap-scheme.shapes.ttl

    A gap is a named reason that something in the source is not carried into the Cascade vocabulary. An adapter that
    reports findings keeps its gaps in one SKOS concept scheme, each under one of the kinds the specification names.
    """

    class TestGivenAGapSchemeAtFaultInOneWay:
        def test_reports_an_adapter_that_names_a_findings_query_and_no_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert "names a bridge:findingsQuery and no bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

    class TestGivenAnAdapterNeedingNoGapScheme:
        def test_reports_nothing_for_an_adapter_that_names_neither_a_findings_query_nor_a_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.findingsQuery, None))
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert not list(gap_scheme.faulty(crate))
