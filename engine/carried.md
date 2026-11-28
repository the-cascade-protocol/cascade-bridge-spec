# What a list of carried fields carries

An adapter's `bridge:carriedFields` names a plain-text file listing the places of its source it carries. This page
says which nodes of a document the list carries, and what a Bridge counts of the rest. Each node is one of three
things: **carried**, **passed through**, or **not carried**.

## The list

UTF-8, one line per place, blank lines allowed, nothing else: there is no comment syntax.

```
AllergyIntolerance/criticality
AllergyIntolerance/code/**
AllergyIntolerance/reaction/note/text
Annotation/text
```

A line is a type, then `/step` for each step below it, then optionally `/**`: the field and everything inside it.

- **A step** is a member's name as the document spells it. An array index is not a step. An XML attribute is
  `@name`. An XML step outside the schema's target namespace carries the prefix the adapter's schema binds to that
  namespace: `POCD_MT000040.Patient/sdtc:raceCode`.
- **A type** is the name the adapter's source schema gives a structure. In a JSON Schema it is the key under
  `definitions` a node's `$ref` reaches: `AllergyIntolerance`, `Annotation`, `Bundle_Entry`. In an XML Schema it is the
  named type of the node's element, `POCD_MT000040.ClinicalDocument`; an anonymous type takes its element's name.
- **A type id.** Where the crate names a `bridge:pathOfTypeIdBelowNode`, a place written as a line (a type, or `*` for
  any) that says where a node states the id of its type, a line may also be `Name = id`, and `Name` is then a type of
  the other lines. FHIR's is `Extension/url`; C-CDA's is `*/templateId/@root`.

  ```
  DataAbsentReason = http://hl7.org/fhir/StructureDefinition/data-absent-reason
  DataAbsentReason/valueCode
  AllergyConcernAct = 2.16.840.1.113883.10.20.22.4.30
  ```

## Matching

The examples read this FHIR document with the list above:

```json
{
  "resourceType": "AllergyIntolerance",
  "patient": {"reference": "Patient/example"},
  "criticality": "high",
  "code": {"text": "Penicillin"},
  "onsetString": "since childhood",
  "reaction": [
    {
      "substance": {"text": "Penicillin V"},
      "manifestation": [{"text": "Hives"}],
      "note": [
        {"authorString": "Dr. Lee", "text": "Hives within an hour of the first dose."},
        {"authorString": "Dr. Shah", "text": "No reaction to amoxicillin since."}
      ]
    }
  ]
}
```

**Reached.** A node is reached when it is the document's root, a line matches it, or a line read from a reached typed
node above it goes on below it. Lines are read only from reached nodes. The root is reached; `reaction` and each `note`
are reached because `AllergyIntolerance/reaction/note/text` goes on below them, so `Annotation/text` is read from each
note.

**A match.** A line matches a node when, read from a reached typed node at or above it, the type and the path are the
line's. `/**` matches the node at the path and everything inside it. `AllergyIntolerance/criticality` matches
`/criticality`; `AllergyIntolerance/code/**` matches `/code` and `/code/text`; each note's `text` is matched from the
AllergyIntolerance, and again by `Annotation/text` from the note. All of these are carried.

**Passed through.** A node on the way to a matched one is passed through: neither carried nor counted. `/reaction/0`
and each note are passed through.

**Not carried.** Every other node met is not carried. It is counted once and nothing inside it is looked at.
`/reaction/0/substance` is one node not carried, and its `text` is not looked at. So a line on a data type
(`Annotation/text`) speaks only inside a field the list reaches, never inside a resource or a field nobody reads.

**The member that states a type** (`resourceType`, a template's `templateId/@root`, an extension's `url`) is never
counted: otherwise every resource would count `AllergyIntolerance/resourceType`.

**A place** of a node not carried is written from the nearest node above it whose type the list names. A note's
`authorString` is `Annotation/authorString`; the substance is `AllergyIntolerance/reaction/substance`, because the
list names no `AllergyIntolerance_Reaction`. A node that states its own type and into which no line reads is one row
under that type or id (`Encounter`), not a row for each of its fields.

**A line that ends on a node that states its own type** (`Bundle/entry/resource`, `AllergyIntolerance/contained`)
carries the place, not what is in it: the node is passed into its type's lines. Where the list has no line of that
type, the node is one row under the type: an Encounter in a Bundle's entry is the row `Encounter`, never a row for each
of its fields under `Bundle/entry/resource/...`.

**An extension or a template by its id.** This Patient, with the list that follows it:

```json
{
  "resourceType": "Patient",
  "extension": [
    {
      "url": "http://hl7.org/fhir/us/core/StructureDefinition/us-core-race",
      "extension": [{"url": "text", "valueString": "Asian"}]
    }
  ],
  "_birthDate": {
    "extension": [{"url": "http://hl7.org/fhir/StructureDefinition/data-absent-reason", "valueCode": "unknown"}]
  }
}
```

```
Patient/extension
Patient/_birthDate/extension
DataAbsentReason = http://hl7.org/fhir/StructureDefinition/data-absent-reason
DataAbsentReason/valueCode
```

A node that states an id the list names is read by that name's lines: the birth date's extension is a
`DataAbsentReason`, and its `valueCode` is carried. A node that states an id the list gives no name is one row whose
place is the id itself: the race extension is the row
`http://hl7.org/fhir/us/core/StructureDefinition/us-core-race   1   /extension/0`. Where the list has no line reaching
`extension` on a type, its extensions are one row, `Patient/extension`, as any other field. An element that states two
ids takes the name of the first in document order for its place, and both names' lines are read: a C-CDA
`ClinicalDocument` stating the US Realm Header `2.16.840.1.113883.10.20.22.1.1` and then the CCD
`2.16.840.1.113883.10.20.22.1.2` takes the US Realm Header's name.

**Lines only add.** No line takes a field away, so no two lines conflict and there is no precedence:
`AllergyIntolerance/code/text` beside `AllergyIntolerance/code/**` adds nothing.

**Where a line goes.** A field that some parents carry and others do not is listed under the parents that carry it:
`AllergyIntolerance/code/text`. A data type line (`CodeableConcept/text`) is written only when the field is carried
everywhere the list reaches that type.

## The count

What a Bridge counts of a document is one row per place of a node not carried, sorted by place:

| column | holds |
|---|---|
| `?place` | the place, as above |
| `?count` | the nodes at that place over the whole document; an array counts once for each element |
| `?first` | the address of the first of them in document order, from the document's root: a JSON Pointer, or an XPath for XML |

The allergy document above counts:

```
?place                                     ?count  ?first
AllergyIntolerance/onsetString             1       /onsetString
AllergyIntolerance/patient                 1       /patient
AllergyIntolerance/reaction/manifestation  1       /reaction/0/manifestation/0
AllergyIntolerance/reaction/substance      1       /reaction/0/substance
Annotation/authorString                    2       /reaction/0/note/0/authorString
```
