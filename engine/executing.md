# Executing a test manifest

**Load the crate and the manifest as one graph**: `ro-crate-metadata.json` as
JSON-LD and the manifest as Turtle, each with the adapter IRI the caller gave
([`library.md`](library.md)) followed by its path as base, so the manifest's
`<../>` is the crate's root entity.

**Apply each entry's type's rule**: its `rdfs:comment` in
[`../vocab/bridge.ttl`](../vocab/bridge.ttl). A Bridge also executes
[`../fixtures/versioning/manifest.ttl`](../fixtures/versioning/manifest.ttl), and
one offering `bridge:sparql-1.1`
[`../fixtures/lift/manifest.ttl`](../fixtures/lift/manifest.ttl) and the Cascade
vocabulary repository's
[`tests/vectors/naming/manifest.ttl`](https://github.com/the-cascade-protocol/cascade-vocabulary/blob/main/tests/vectors/naming/manifest.ttl), each loaded on
its own.

**Fail an entry whose findings are not what the test names.** `test` reports a conversion entry `earl:failed`, with
`bridge:findingsAreWhatTheTestNames` as the `bridge:failedCheck` of its result, when:

- the findings it produces are not the notes its result names in `bridge:expectedFindingRows`: a finding with no note, a
  note with no finding, an address that selects no node or more than one, or a finding a row cannot hold
  ([`bridge:IsomorphicConversionTest`](../vocab/bridge.ttl));
- the rows file it names cannot be read;
- the test names no rows file, and the conversion writes a finding of a broken source schema rule, of the produced
  graph at `sh:Violation`, `bridge:predicateNotDeclared` or `bridge:addressNotOneNode`: a test whose input breaks one of
  these on purpose names the findings that say so.

It is one check, not one for each, because an author fixes each in one place: the notes the test names, or what the
conversion writes. A graph that is not the expected graph fails the entry and names no check, so an entry that must
fail by a check names no expected graph.

Addresses are compared as steps, each step by name, namespace and position, never as written: a finding's address is
read by following it through the document and writing the node it selects, so
`*[namespace-uri()='urn:hl7-org:v3' and local-name()='section'][1]` and
`*[local-name()='section' and namespace-uri()='urn:hl7-org:v3'][1]` are one step, as are a JSON Pointer and its
percent-encoded spelling.

**Judge a report against the outcomes a manifest lists.** An entry that lists a `bridge:expectedFailedCheck` must be
reported `earl:failed` with that check as the `bridge:failedCheck` of its result;
[`faults-of-a-report.rq`](faults-of-a-report.rq) finds each fault of a report, of these entries and every other. A
report has one base, the one under which the most of its tests are entries at the same path, and a test is the entry
at the same path under that base and no other; where no base makes any test an entry, every entry has no outcome. A
graph in which more than one node holds `mf:entries` holds more than one manifest, and the query returns one fault that
says so and no other.
With `?everyOutcome` bound it also returns each result it finds no fault in, its fault empty, which is how the
compatibility tool's case report learns which entry each test is. A
Bridge is held to
[`../fixtures/synthetic-json-adapter-with-failing-entries/`](../fixtures/synthetic-json-adapter-with-failing-entries/)
this way: a report that gives every entry `earl:passed` is refused.

**Report in EARL**: one `earl:Assertion` per entry, `earl:test` the entry's IRI,
`earl:subject` the Bridge, `earl:mode earl:automatic`, and an `earl:TestResult`
carrying the `earl:outcome`. A report is never written back to the adapter.

Every entry is `earl:inapplicable` when the adapter requires a profile the
Bridge does not offer, and `earl:failed` when the adapter cannot be prepared.
Otherwise an entry of a type the Bridge does not know is `earl:inapplicable`,
and one that cannot be run is `earl:failed`.
