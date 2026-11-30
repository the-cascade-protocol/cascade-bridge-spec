import gap_scheme
from _terms import BRIDGE


class TestAnAdaptersGapScheme:
    """An adapter's gap scheme · adapter/profile/must/gap_scheme.py

    A gap is a named reason that something in the source is not carried into the Cascade vocabulary. An adapter that
    reports findings names a gap scheme.
    """

    class TestGivenAGapSchemeAtFaultInOneWay:
        def test_reports_an_adapter_that_names_a_findings_query_and_no_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert "names a bridge:findingsQuery and no bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

        def test_reports_an_adapter_whose_mapping_refuses_and_that_names_no_gap_scheme(self, crate):
            crate.graph.remove((crate.root, BRIDGE.findingsQuery, None))
            crate.graph.remove((crate.root, BRIDGE.gapScheme, None))
            assert "writes bridge:gap and no bridge:gapScheme" in "\n".join(gap_scheme.faulty(crate))

    class TestGivenAnAdapterNeedingNoGapScheme:
        def test_reports_nothing_for_an_adapter_with_no_findings_query_refusing_mapping_or_gap_scheme(self, crate):
            for named in (BRIDGE.findingsQuery, BRIDGE.mapping, BRIDGE.gapScheme):
                crate.graph.remove((crate.root, named, None))
            assert not list(gap_scheme.faulty(crate))
