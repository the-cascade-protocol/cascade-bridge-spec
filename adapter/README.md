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
  `bridge:documentTableQuery`, `bridge:detectQuery`, `bridge:gapScheme`, `bridge:sourceAccounting`, `bridge:carriedFields`,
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

## Saying what a mapping is about

A reader asks how an adapter handles codes, dates, references, who the patient is or free text. Tag what answers
with `bridge:concern`, one concept of the scheme `bridge:concerns`
(`https://ns.cascadeprotocol.org/bridge/v1-draft#concerns`): `bridge:concernCodes`, `bridge:concernDates`,
`bridge:concernReferences`, `bridge:concernIdentity` or `bridge:concernText`. The tag is optional and at most one, on

| what is tagged | where it is written | what checks it |
|---|---|---|
| an accounting entry | the `bridge:PathEntry` in the file `bridge:sourceAccounting` names | [`profile/must/source_accounting.py`](profile/must/source_accounting.py) |
| a gap | the `skos:Concept` in the file `bridge:gapScheme` names | [`profile/must/gap_scheme.py`](profile/must/gap_scheme.py) |
| a test case | the test in the manifest `bridge:testManifest` names | [`profile/must/shapes.py`](profile/must/shapes.py) |

## Naming a source's kinds of record

Some sources name a kind of record by an identifier, as a C-CDA names a template by its `templateId` root, and a tool
showing the adapter to a reader needs the name in words. Where the adapter's `bridge:inSourceRecordType` values are
identifiers, declare it with `bridge:sourceRecordTypesAreIdentifiers true` on the adapter in the crate (and the term in
the crate's `@context`). An adapter that declares nothing, or false, is not checked: a FHIR resource type is already a name.

When it is declared, each `bridge:inSourceRecordType` value of the accounting is the `skos:notation` of one `skos:Concept`
written in the same file `bridge:sourceAccounting` names, carrying one `skos:prefLabel`, a name in words that is not the
id itself, and a `dct:source` naming where the source publishes the name (the check does not read `dct:source`).
Checked by [`profile/must/record_type_names.py`](profile/must/record_type_names.py).

```turtle
<https://example.org/templates/2.16.840.1.113883.10.20.22.4.7> a skos:Concept ;
  skos:notation "2.16.840.1.113883.10.20.22.4.7" ;
  skos:prefLabel "Allergy - Intolerance Observation"@en ;
  dct:source <https://www.hl7.org/ccdasearch/templates/2.16.840.1.113883.10.20.22.4.7.html> .
```

## Saying which issue tracks a gap

Link the issue or pull request that tracks a gap from the gap with `rdfs:seeAlso`. It is optional, and a gap may carry
more than one. Each value is an IRI of the form `https://github.com/<owner>/<repo>/issues/<n>` or
`https://github.com/<owner>/<repo>/pull/<n>`, with nothing after the number, no trailing slash, query or fragment; the shape
in [`../shapes/gap-scheme.shapes.ttl`](../shapes/gap-scheme.shapes.ttl) refuses any other value. It is not
`bridge:closedBy`, which names the Cascade term that would let the adapter carry the gap.

## Saying where a place stands in each form of a path

Some formats write one place several ways: FHIR writes the same element at the top of a resource, in a Bundle's entry, in a
resource another contains and in one a Bundle's entry contains. A tool reading the adapter, and an explorer of it, must be
told these are one place. An envelope says it with optional properties, each a path of the source format
(for JSON, as in [`engine/sparql.md`](../engine/sparql.md)), defined in [`vocab/bridge.ttl`](../vocab/bridge.ttl) and checked by
[`profile/must/envelope.ttl`](profile/must/envelope.ttl):

| property | FHIR R4, Bundle envelope | FHIR R4, resource envelope |
|---|---|---|
| `bridge:pathOfContentInRecord` | `/resource` | empty |
| `bridge:pathOfContainedContentBelowContent` | `/contained` | `/contained` |
| `bridge:pathOfRecordKindBelowContent` | `/resourceType` | `/resourceType` |

A `bridge:sourcePath` that begins with a form's prefix and a `/` is that prefix, the form, and the place after it; the
longest prefix is the form. An envelope's content form has its `bridge:pathOfContentInRecord` as its prefix, and its contained
form that and its `bridge:pathOfContainedContentBelowContent`. An envelope that declares none of the three has no form, and an
adapter with no form reads each path as its own place. No two forms of an adapter are the same path, whether each is a content prefix
or a content prefix followed by the contained prefix, and whichever envelopes declare them; one form's prefix may lie inside another's. A prefix
must not equal a real member name of the source in another form: a `resource` member of a record read in the resource
envelope would make `/resource/code` read as the Bundle form.

A form is a content prefix, empty or not, and the contained prefix after it or not. Exactly one entry stands for a path where
any does, the nearest of three, and the farther two have no part in it; a path is accounted for where some entry stands for it:

1. the entry at the path itself;
2. for a path in a contained form under a content prefix, the entry at the same place in the contained form of no content
   prefix, such as `/contained/id` for `/resource/contained/id`;
3. the entry for the place, one whose `bridge:sourcePath` begins with no form's prefix and a `/`.

So an entry for a place stands in every form that has a prefix, an entry in the contained form of no content prefix stands
in that contained form under each content prefix, and an entry written with a content prefix stands for its own path alone.
What stands for a path stands whole: its verdict, `bridge:namesGap`, `bridge:adapterReportsGap`, `bridge:lookupIn` and
`bridge:lookupNamesGap`, `bridge:carriedAs`, `bridge:because`, `bridge:concern` and `bridge:sameFactAs`, as written.
A form is reached only where the path it would be written at reads as that form: with the forms `/resource` and
`/resource/contained` and none at `/contained`, an entry for `/contained/id` is a place, and stands for
`/resource/contained/contained/id` and not for `/resource/contained/id`, which is the place `/id` of the form
`/resource/contained`. An accounting that writes an entry for every form of every place says what it said. A finding names a path
as the document writes it, never as its place. A `bridge:sameFactAs` names a place, read in the form of the path its entry stands at: for
an entry as written, its own path's form, and for a copy, the form of the path the copy stands at. One naming the path of an
entry as written is read as written. It is refused where no entry stands for what it names in either reading.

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

## Testing a path the accounting names nowhere

A test case expects `cascade:SourcePathNotAccounted` only where it tests that finding, and then names each such path on
the case in the manifest with `bridge:testsUnaccountedSourcePath`, written as the finding's `sh:value` writes it:

    <#a-record-holding-a-path-nothing-names> a bridge:IsomorphicConversionTest ;
      bridge:testsUnaccountedSourcePath "/ExampleRecord/Novelty" ;

An engine's `survey` ([`../engine/command.md`](../engine/command.md#survey)) lists such paths over a folder of real documents.

Any other such path wants an entry that stands for it, so that it is accounted for: one whose `bridge:sourcePath` is that path as
the record writes it; or, for a path in a contained form under a content prefix, the same place in the contained form of no
content prefix (`/contained/novelty` for `/resource/contained/novelty`); or its place, where the adapter declares the form it is
written in ([above](#saying-where-a-place-stands-in-each-form-of-a-path)). An entry on a path above it does not stand for it
([`profile/must/unaccounted_paths.py`](profile/must/unaccounted_paths.py)).

## When a test entry fails by the accounting

A test entry fails where its input holds a path the accounting marks `bridge:carried` or `bridge:carriedInPart`, and the
conversion neither writes one of the properties the path's `bridge:carriedAs` names nor reports a finding that meets it.
The failure names the path, its address in the input, the class and the properties
([`../engine/executing.md`](../engine/executing.md)); it names a sample where there are many, and an engine that
offers `--owed` (not every one does) lists every one with `test <adapter> --owed`, one per line, as
`convert <adapter> <input> --owed` does for one input ([`../engine/command.md`](../engine/command.md)). It is
answered in one of two ways:

- Write the property: make the mapping construct one of those properties on a record of that class.
- Report what is not carried: have the findings query report a finding at the value, whatever its body, or at an
  element above it with the path's entry made `bridge:carriedInPart` naming the `bridge:namesGap` that finding's body
  is. A `bridge:carried` entry with a finding at the value itself passes. A value of an enclosing element that no
  record carries is reported by a finding at that value, which meets the occurrence whichever record it is held to.

A path no Cascade predicate carries whose loss your own findings query reports at each value, such as a contact point
with the number it holds, is `bridge:noHome` naming that gap by `bridge:adapterReportsGap` instead of `bridge:namesGap`:
a Bridge then reports nothing for it, and fails a test entry whose input holds the path where no finding of that gap is
addressed at the value, inside it, or at an element holding it whose own path's entry names that gap too, in a record
of any kind, or in no record. So one finding at the contact point `/telecom/0` answers for its `system` and `value`
when the entries for `/telecom`, `/telecom/system` and `/telecom/value` all name the gap, and a finding at the record
answers for nothing. In XML an attribute is content, so `<telecom nullFlavor="UNK"/>` is not empty: under an entry on
`telecom` naming a `bridge:adapterReportsGap`, your query owes it a finding as it owes one to
`<telecom value="tel:+1-555-0100"/>`. A path that some kinds of record carry and others lose stays
`bridge:carriedInPart`, and names by `bridge:adapterReportsGap` the gap each other kind loses it to; there, an
occurrence no record of its `bridge:carriedAs` classes holds is met by that gap alone, and one such a record holds is
met as any carried occurrence is, never by that gap above it. Name as many as your queries report.

A finding whose body is a gap of kind `bridge:elementNotCarried`, addressed at the element nothing of which is carried,
answers for everything in the element where no record the conversion wrote stands in it: nothing in it is owed, and no
entry names that gap. A `bridge:carriedInPart` entry may not name one.

## Showing an adapter to a reader

[`../scripts/adapter_explorer.py`](../scripts/adapter_explorer.py) builds a page from a git checkout of an adapter: its
source paths as a tree to open like folders, by kind of record, by concern and what it does not carry, and each mapping
beside the test case that holds the adapter to it. It reads only what the adapter declares, so what the page lacks is
fixed in the adapter, by the tags above.

    python3 scripts/adapter_explorer.py <adapter> --vocabulary <cascade-vocabulary> \
        --repository https://github.com/<owner>/<adapter> --report <conformance report URL> --out <empty folder>

The labels of terms come from the files the crate's `bridge:vocabularyFile` names in `<cascade-vocabulary>`. Serve the
folder over HTTP: the page reads a place's mappings and a test case's files when a reader opens them.
