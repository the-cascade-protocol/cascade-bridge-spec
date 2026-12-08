# An adapter

An adapter turns documents of one source format into Cascade records. It is a repository holding:

- **tables**, `tables/*.yaml`: for each kind of record, where its records stand in a document and its rows, each row a
  path in the source, a predicate and a rule;
- **rules** its format alone needs, in Rust, beside the shared rules of the converter,
  [cascade-bridge-rs](https://github.com/the-cascade-protocol/cascade-bridge-rs);
- its own namespace under `vocab/`: its gaps and its lookup tables;
- the schema its format publishes, under `schema/`.

It is built with the converter into one WebAssembly module, which a runtime loads, and into one command-line program.
A format has one adapter.

The converter knows no source format. It also holds, in one copy, what every adapter is built, packed, checked and
released with: the scripts of its `adapter/` folder and the workflow steps `.github/actions/adapter-*`. An adapter
runs the scripts through its own `adapter.sh`, and names the steps in its workflow, both at the commit of the
converter its `Cargo.toml` names. An adapter is judged by `sh adapter.sh check`, which is also what the converter's
CI runs on it.

This page holds only what every adapter and every runtime must agree on. How a table is read is the converter's to
say, and what its rows carry is each adapter's.

## The module

`sh adapter.sh build` writes `dist/adapter.js`, `dist/adapter_bg.wasm`, `dist/adapter.d.ts` and `dist/built-from`,
which holds the commit the module was built from. The module exports one class,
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
| `findings` | what was not carried: see [findings](#findings) |
| `notCarried` | where asked for: each place of the document nothing carries, as `place`, how many values stand there as `count`, and the place of the first as `first` |
| `timings` | each stage and the seconds it took |

A failure is thrown as an `Error` named `AdapterError`. Its `kind` is `document` where the adapter does not read the
document, and `facts` otherwise.

The graph depends on the document and the facts alone, never on what a pod holds.

## The command-line program

Each adapter also builds a native program on the converter's one `cli::main`: `cascade-fhir-r4`, `cascade-ccda`.

```
<program> <adapter folder> <document> [--facts <file.ttl>] [--out <file.nt>]
          [--findings <file.tsv>] [--not-carried <file.tsv>] [--source-schema]
```

It converts one document, and says on standard error how long each stage took. An adapter's check holds the program
and the module to one graph for one document.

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

A table file is YAML. The converter refuses a member it does not know, a rule it does not know, and anything a row
gives its rule that the rule does not take.

| member | what it says |
|---|---|
| `kind` | the kind of record the rows are for. `all` holds rows several kinds share: every kind's where the file names no source, else those of every kind of the sources it names |
| `from` | which parts of a document are of this kind: one source, or a list of several, and the rows are for each |
| `becomes` | the class a record of this kind is; a kind with none is no record, and its rows only report |
| `key` | for a record the source gives no id: what tells it from another of its kind. The adapter reads it |
| `told_by` | what the adapter reads to tell that a part is of this kind |
| `alone` | `true` for a kind that takes none of the rows of `all` |
| `gaps` | by name, a gap for every table of the adapter: under a rule's name, the gap its refusals are reported under where a row names none; under a name a rule reports by, the gap of that |
| `rows` | the rows |

A source, one item of `from`:

| member | what it says |
|---|---|
| `type` | what the source calls a thing of this kind |
| `when` | which things of that type, where the adapter tells several kinds apart |
| `at` | where in a document things of this kind stand: a path the adapter reads |
| `with` | what else tells a thing of this kind, by names the adapter gives a meaning |
| `alone` | `true` where things from this source take none of the rows of `all` |

A row:

| member | what it says |
|---|---|
| `path` | where the value is: a JSONPath ([RFC 9535](https://www.rfc-editor.org/rfc/rfc9535)), or for XML a path of element names with slashes, `@name` an attribute, `text()` an element's text, `name[]` the children of that name together as one list, and `name[path=value]` the children of that name that have that value at that path, as `observation[templateId/@root=1.2.3]`. A list of paths reads the first that reaches a value. Without it, the record itself. |
| `predicate` | the predicate the value is written with |
| `rule` | the rule that reads the value, by name |
| `with` | what the rule is given |
| `gap` | the gap a value the rule refuses is reported under |
| `gaps` | for a rule that reports several things, the gap of each, by the name the rule reports it under |
| `on` | what the statement is about: `version` (the default), `record` or `arrival` |
| `together` | `true` where the rule reads everything the path reaches at once, as one list, in place of each value in turn |

A row with a gap and no predicate writes nothing and only reports. Every gap an adapter reports is named in its
tables.

The rules every adapter has, each with its vectors, are in the
[converter](https://github.com/the-cascade-protocol/cascade-bridge-rs): `text`, `said`, `first`, `whole-number`,
`boolean`, `one-of`, `read-as`, `stated` and `not-carried`. `read-as` reads a written word as another, by the row's
`values`: `INT=prescribed EVN=reportedUse`. A rule one format alone needs is in its adapter.

A rule says which members of the value it reads, each a path of member names with slashes; a number in one is a
place in the list before it, from 0, so `value/0/originalText` is the first value's alone. From that and the rows'
paths the converter works out the places of a document nothing carries.

## Findings

A finding is a value of the source that was not carried, or not wholly:

| member | what it is |
|---|---|
| `gap` | the gap the value fell in, an IRI |
| `record` | the record's selector in the document |
| `at` | where the value is, from the record |
| `value` | what was found there, as an N-Triples term, where there is one |

An adapter declares its gaps in a SKOS scheme of its own under `vocab/`. Each is `skos:broader` than one of the kinds
of [`bridge:gapKinds`](../vocab/bridge.ttl). Three gaps are the converter's own: `bridge:versionNotKept`,
`bridge:schemaRuleUnnamed` for everything the source schema's check finds, and `bridge:carriedWithLoss` for a
record's address that is no IRI and so is not written.

## What an adapter publishes

For every commit of its default branch, and every head of a pull request from the repository itself, that passes its
check, an adapter publishes a pre-release tagged `build-<commit>`. It holds one asset, `adapter.tgz`, with one
folder, `adapter/`: the files of `dist/`, `tables/`, `schema/`, the Turtle files of `vocab/`, `LICENSE` and
`SOURCES.md`. A runtime needs nothing else, and no Rust. A commit of the default branch keeps its build. A pull
request keeps the build of its head alone, and loses that too where it is closed without merging.

## How a runtime picks a build

- With a checkout of the adapter beside it: the module in the checkout's `dist/` where it is built, and one whose
  `dist/built-from` is not the commit the checkout is at is refused; else, for a checkout with nothing uncommitted,
  the build of its commit.
- With no checkout: the build of the head of the adapter pull request that the runtime's own pull request names on a
  `Depends-On:` line; else the newest build among the last 100 commits of the adapter's default branch.

Nothing pins a runtime to one build. See [`../compatibility.md`](../compatibility.md).
