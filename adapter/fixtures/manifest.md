# The test manifest

An adapter declares its cases as a W3C test manifest (`mf:`) in Turtle, named by
the crate's `bridge:testManifest`, and a Bridge executes it
([`../../engine/executing.md`](../../engine/executing.md)). What it carries is
`<#Manifest>` in [`../../shapes/bridge.shapes.ttl`](../../shapes/bridge.shapes.ttl);
how each entry type is judged is that type's `rdfs:comment` in
[`../../vocab/bridge.ttl`](../../vocab/bridge.ttl).
[`../../fixtures/synthetic-adapter/fixtures/manifest.ttl`](../../fixtures/synthetic-adapter/fixtures/manifest.ttl)
is one that passes.

Relative IRIs resolve against the manifest's own location, so `<../>` is the
crate's root entity.

## When a test names its graph

A conversion test names `bridge:expectedGraph` only where it is about the graph.

## When a test names its notes

A conversion test names a rows file, `bridge:expectedFindingRows`
([how the file is written](README.md#notes-and-the-file-that-lists-them)), when

- **it is about a note**: its name and description say that a path raises a gap, or that a note sits at a record;
- **its input breaks the source schema on purpose**, whatever the test is about: the rows list the broken rules, and the
  profile holds every input to its schema except where its test's notes record the failure;
- **it is the test of a findings query**: each body a findings query writes keeps at least one rows test, because only a
  rows test notices a query that stops reporting or reports at the wrong record.

Any other test names none, and compares no notes. A test that names no notes file is failed when the conversion writes

- a finding of a broken rule of the source schema;
- a finding of the produced graph at `sh:Violation`, or `bridge:predicateNotDeclared`;
- `bridge:addressNotOneNode`, an address of the adapter's findings query that selects other than one node.

Two things are no longer caught by a test about none of them: `bridge:versionNotKept`, which written wrongly
changes the expected graph as well; and a note of a SHACL result below `sh:Violation`.

