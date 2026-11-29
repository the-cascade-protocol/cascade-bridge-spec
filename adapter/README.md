# Building an adapter

An adapter is a package of data for one XML or JSON source format, with no code in it.

| to find out | look at |
|---|---|
| what a working package looks like, to copy | [`../fixtures/synthetic-adapter/`](../fixtures/synthetic-adapter/) for XML, [`../fixtures/synthetic-json-adapter/`](../fixtures/synthetic-json-adapter/) for JSON |
| what is checked, one requirement per file | [`profile/must/`](profile/must/) |
| how each requirement behaves, one test per rule | [`../tests/adapter_profile/`](../tests/adapter_profile/), `test_<requirement>.py` |
| whether your package passes | [`validation.md`](validation.md) |
| what a term means | [`../vocab/bridge.ttl`](../vocab/bridge.ttl) |
| what your queries run over | [`../engine/sparql.md`](../engine/sparql.md) |

A failing run prints what was wanted. The rest of this directory is what none of
the above can show: [`ro-crate-metadata.md`](ro-crate-metadata.md),
[`fixtures/README.md`](fixtures/README.md), [`fixtures/manifest.md`](fixtures/manifest.md).

## What the crate lists

An entry in `ro-crate-metadata.json` is for a file the Bridge or a runtime finds by its role, a file copied from
elsewhere, or a dataset the adapter references. Nothing else is listed.

- **A role** is a property of the root entity or an envelope that names the file: `bridge:mapping`, `bridge:findingsQuery`,
  `bridge:documentTableQuery`, `bridge:detectQuery`, `bridge:gapScheme`, `bridge:carriedFields`,
  `bridge:table`, `bridge:sourceSchema`, `bridge:schemaImport`, `bridge:documentSchema`, `bridge:testManifest`. The entry is the file's
  `@id`, `@type` and `encodingFormat`, and where a table's rows came from; no name, size, digest or licence of an own file.
- **A file copied from elsewhere** says where from (`isBasedOn`), its `license`, its `sha256` and the publisher's digest
  where the publisher gave one.
- **A dataset the adapter references** (`bridge:dataset`) is a `Dataset` with a `contentUrl`, where a Bridge fetches it.
- **A test's files** (its input, expected graph, findings, facts) are named by the test in the test manifest and are not
  listed. A test's description is the test's `rdfs:comment` there.

In [`../fixtures/synthetic-adapter/`](../fixtures/synthetic-adapter/ro-crate-metadata.json), `in/example-record.rq` is
listed because `bridge:mapping` names it, and `fixtures/in/example-0002.xml` because it is a copy of
`https://example.org/synthetic-adapter/records/example-0002.xml`, with that publisher's `md5`. `fixtures/in/example-0001.xml`
is in no entry: the manifest's test `example-0001` names it.

## Saying which issue tracks a gap

Link the issue or pull request that tracks a gap from the gap with `rdfs:seeAlso`. It is optional, and a gap may carry
more than one. Each value is an IRI of the form `https://github.com/<owner>/<repo>/issues/<n>` or
`https://github.com/<owner>/<repo>/pull/<n>`, with nothing after the number, no trailing slash, query or fragment; the shape
in [`../shapes/gap-scheme.shapes.ttl`](../shapes/gap-scheme.shapes.ttl) refuses any other value. It is not
`bridge:closedBy`, which names the Cascade term that would let the adapter carry the gap.

## Saying what the adapter carries

An adapter never carries everything in a document. One plain file says what it does carry, named in the crate by
`bridge:carriedFields`, a `File` declared `text/plain`; FHIR's would be `vocab/fhir-carried.txt`.

**The list.** One line per place, the type first, then the path, as the standard names them:

```
AllergyIntolerance/criticality
AllergyIntolerance/code/**
AllergyIntolerance/reaction/note/text
Annotation/text
```

The type is the source schema's name for the structure (a JSON Schema's `definitions` key, an XML Schema's named
type), and these are the schema's names, not the ones a FHIR reader would guess: a reaction is
`AllergyIntolerance_Reaction`, not `AllergyIntolerance.reaction`, and a C-CDA act is `POCD_MT000040.Act`. A step is a
member's name as the document spells it, never an array index, and an XML attribute is `@name`. `/**` means the field
and everything inside it. A line on a data type, `Annotation/text`, applies to every note the other lines read into,
and to no other.

A node that says what it is (a FHIR resource by its `resourceType`, an extension by its `url`, a C-CDA element by its
`templateId`) is read by the lines of what it says, whichever field holds it. The crate's one or more
`bridge:pathOfTypeIdBelowNode` say where a node says it: for FHIR `*/resourceType` and `Extension/url`, for C-CDA
`*/templateId/@root`. An extension or a template is named on a line of its own, by its id, and then has lines:

```
Patient/_birthDate/extension
DataAbsentReason = http://hl7.org/fhir/StructureDefinition/data-absent-reason
DataAbsentReason/valueCode
```

The first line leads the Patient's `_birthDate` to its extensions, and the extension that says it is a
`data-absent-reason` is read by the two lines under its name, so its `valueCode` is carried. An extension or a
template the list does not name is one counted row, named by its id.

**Where to write a line.** A field that some parents carry and others do not is listed under the parents that carry it:
`AllergyIntolerance/code/text`. A data type line (`CodeableConcept/text`) is written only when the field is carried
everywhere the other lines read into that type.

**Not listed means not carried.** `AllergyIntolerance/onsetString` is not carried because it is not there. Nobody
writes a line, a reason or a verdict for it.

**You keep it true.** A change that makes the adapter carry a field adds its line and a test whose expected result
shows the value arriving: the mapping starts reading `onsetString`, so the change adds `AllergyIntolerance/onsetString`
and an input and expected result holding "since childhood". No tool compares the list with the mappings; a wrong line
is a bug, fixed with a test. A change that removes triples from an expected result says in its pull request
description which field stopped being carried, and its line leaves the list.

**What fails a build.** A test whose conversion no longer matches its expected result: that is how a carried field
that stops being carried is caught. Nothing about an unlisted field ever fails.

How a document's nodes match the lines, and what a Bridge counts of the rest, is
[`../engine/carried.md`](../engine/carried.md).

## Showing an adapter to a reader

[`../scripts/adapter_explorer.py`](../scripts/adapter_explorer.py) builds a page from a git checkout of an adapter: a page
for each type its list of carried fields names, with the lines of the list that begin with the type, and its gaps and
test cases. It reads only the files the crate names, so what the page lacks is fixed in the adapter's list.

    python3 scripts/adapter_explorer.py <adapter> --repository https://github.com/<owner>/<adapter> \
        --report <conformance report URL> --out <empty folder>

Under a line, the page shows what the names of the adapter's tests (`tests/**/*.test.*js`) that begin with the line say
after it. Serve the folder over HTTP: the page reads a test case's files when a reader opens it.
