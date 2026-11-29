# The test manifest

An adapter declares its cases as a W3C test manifest (`mf:`) in Turtle, named by
the crate's `bridge:testManifest`, and a Bridge executes it
([`../../engine/executing.md`](../../engine/executing.md)). What it carries is
`<#Manifest>` in [`../../shapes/bridge.shapes.ttl`](../../shapes/bridge.shapes.ttl);
how each entry type is judged is that type's `rdfs:comment` in
[`../../vocab/bridge.ttl`](../../vocab/bridge.ttl).
[`../../fixtures/synthetic-adapter/fixtures/manifest.ttl`](../../fixtures/synthetic-adapter/fixtures/manifest.ttl)
is one that passes.

A test case may name its concern with `bridge:concern`; the profile module that reads the tag is
[`../profile/must/shapes.py`](../profile/must/shapes.py), and the tag is described in
[`../README.md`](../README.md#saying-what-a-mapping-is-about).

Relative IRIs resolve against the manifest's own location, so `<../>` is the
crate's root entity.

## When a test names its graph

A conversion test names `bridge:expectedGraph` only when it is about the graph the conversion writes. A test about
the accounting or its notes names none, and one that must fail by a check names none.

## When a test names its notes

A conversion test names a rows file, `bridge:expectedFindingRows`
([how the file is written](README.md#notes-and-the-file-that-lists-them)), when

- **it is about a note**: its name and description say that a path raises a gap, or that a note sits at a record;
- **its input breaks the source schema on purpose**, whatever the test is about: the rows list the broken rules, and the
  profile holds every input to its schema except where its test's notes record the failure;
- **it is the test of a findings query**: each body a findings query writes keeps at least one rows test, because only a
  rows test notices a query that stops reporting or reports at the wrong record.

Any other test names none, and compares no notes. An input that carries a path no entry of the accounting names is not
broken: its test names the path by `bridge:testsUnaccountedSourcePath`.

A test is failed by a Bridge, whatever it names, when the conversion writes `cascade:SourcePathNotAccounted` at a path the
test does not name by `bridge:testsUnaccountedSourcePath`, or the test names a path at which it writes none. A test that
names no notes file, of either form, is also failed when the conversion writes

- a finding of a broken rule of the source schema;
- a finding of the produced graph at `sh:Violation`, or `bridge:predicateNotDeclared`;
- `bridge:addressNotOneNode`, an address of the adapter's findings query that selects other than one node.

Two things are no longer caught by a test about none of them: a lookup finding, and `bridge:versionNotKept`, either of
which written wrongly changes the expected graph as well; and a note of a SHACL result below `sh:Violation`.

A conversion test names at most one of `bridge:expectedFindingRows` and `bridge:expectedFindings`, which names the same
notes as a Turtle graph and is read until it is taken out of conversion tests.
