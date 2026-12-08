# An adapter

An adapter turns documents of one source format into Cascade records. It is a repository holding:

- **tables**, `tables/*.yaml`: one for each kind of record, each row a path in the source, a predicate and a rule;
- **rules** its format alone needs, in Rust, beside the shared rules of the converter,
  [cascade-bridge-rs](https://github.com/the-cascade-protocol/cascade-bridge-rs);
- its own namespace under `vocab/`: its gaps and its lookup tables.

It is built with the converter into one WebAssembly module. A format has one adapter. An adapter is judged by its own
check, `sh check.sh`, which is also what the converter's CI runs on it.

This page holds only what every adapter and every runtime must agree on. How a table is read is the converter's to
say, and what a mapping carries is each adapter's.

## The module

The build writes `dist/adapter.js`, `dist/adapter_bg.wasm` and `dist/adapter.d.ts`. The module exports one class,
`Adapter`, the same name in every adapter:

| member | what it is |
|---|---|
| `Adapter.mediaType()` | the media type of the documents the adapter reads |
| `Adapter.files()` | the files of its repository it is made from: each a path, or a folder ending `/` for every file in it |
| `Adapter.schemaFiles()` | the files a caller also gives it to have a document checked against its format's schema |
| `new Adapter(files)` | makes the adapter; `files` is a `Map` from each file's path to its text |
| `accepts(document)` | whether the adapter reads these bytes |
| `convert(document, facts?, factsIri?, notCarried?, sourceSchema?)` | converts one document |

`convert` returns:

| member | what it is |
|---|---|
| `graph` | the graph, as N-Triples bytes |
| `triples`, `records` | how many of each |
| `findings` | what was not carried: see [findings](#findings) |
| `notCarried` | where asked for and offered: each place of the document no row carries, as `place`, `count` and `first` |
| `notBuilt` | behaviour the converter does not have yet that the document called for, and how often |
| `timings` | each stage and the seconds it took |

A failure is thrown as an `Error` named `BridgeError`. Its `kind` is `document` where the adapter does not read the
document, and `facts` otherwise.

The graph depends on the document and the facts alone, never on what a pod holds.

## Facts supplied with a document

A caller says what it knows of a document beside its bytes as Turtle, about
[`bridge:thisDocument`](../vocab/bridge.ttl) and `bridge:thisImport`. The Turtle is read against `factsIri`, by
default `urn:cascade:facts`. The graph names the document by the SHA-256 of its bytes, as an `ni:` name
([RFC 6920](https://www.rfc-editor.org/rfc/rfc6920)), in place of `bridge:thisDocument`.

## Names

A record and a version are named by the Cascade vocabulary's naming rules. Their vectors are the vocabulary's
[`tests/vectors/naming/`](https://github.com/the-cascade-protocol/cascade-vocabulary/tree/main/tests/vectors/naming),
written with the test terms of [`vocab/bridge.ttl`](../vocab/bridge.ttl).

## A table

A table file is YAML. The converter refuses a member it does not know.

| member | what it says |
|---|---|
| `kind` | the kind of record the rows are for; `all` holds the rows every kind has |
| `from` | which parts of a document are of this kind, as `resourceType` and `when` |
| `becomes` | the class a record of this kind is; a kind with none is no record, and its rows only report |
| `told_by` | what the adapter reads to tell that a part is of this kind |
| `alone` | `true` for a kind that takes none of the rows of `all` |
| `gaps` | by rule name, the gap a rule's refusals are reported under where a row names none |
| `rows` | the rows |

A row:

| member | what it says |
|---|---|
| `path` | where the value is: a JSONPath ([RFC 9535](https://www.rfc-editor.org/rfc/rfc9535)), or for XML a path of element names. A list reads the first path that reaches a value. Without it, the record itself. |
| `predicate` | the predicate the value is written with |
| `rule` | the rule that reads the value, by name |
| `with` | what the rule is given |
| `gap` | the gap a value the rule refuses is reported under |
| `on` | what the statement is about: `version` (the default), `record` or `arrival` |

A row with a gap and no predicate writes nothing and only reports. The shared rules, each with its vectors, are in the
converter's [`crates/convert`](https://github.com/the-cascade-protocol/cascade-bridge-rs/tree/main/crates/convert).

## Findings

A finding is a value of the source that was not carried, or not wholly:

| member | what it is |
|---|---|
| `gap` | the gap the value fell in, an IRI |
| `record` | the record's selector in the document |
| `at` | where the value is, from the record |
| `value` | what was found there, as an N-Triples term, where there is one |

An adapter declares its gaps in a SKOS scheme of its own under `vocab/`. Each is `skos:broader` than one of the kinds
of [`bridge:gapKinds`](../vocab/bridge.ttl), and may name with `bridge:closedBy` the Cascade term whose declaration
would close it. Two gaps are the converter's own: `bridge:versionNotKept`, and `bridge:schemaRuleUnnamed` for
everything the source schema's check finds.

## What an adapter publishes

For every commit of its default branch, and every head of a pull request from the repository itself, an adapter
publishes a pre-release tagged `build-<commit>`. It holds one asset, `adapter.tgz`, with one folder, `adapter/`: the
three files of `dist/`, and the files `Adapter.files()` and `Adapter.schemaFiles()` name. A runtime needs nothing
else, and no Rust.

## How a runtime picks a build

- With a checkout of the adapter beside it: the module in the checkout's `dist/` where it is built; else the build of
  the checkout's commit.
- With no checkout: the build of the head of the adapter pull request that the runtime's own pull request names on a
  `Depends-On:` line; else the newest build among the last 100 commits of the adapter's default branch.

Nothing pins a runtime to one build. See [`../compatibility.md`](../compatibility.md).
