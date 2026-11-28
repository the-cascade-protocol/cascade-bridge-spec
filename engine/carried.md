# What a list of carried fields carries

An adapter's `bridge:carriedFields` names a plain-text file listing the places of its source it carries. This page
says which nodes of a document the list carries, and what a Bridge counts of the rest. Each node is one of three
things: **carried**, **passed through** (on the way to a carried one: neither carried nor counted), or **not carried**
(counted).

## The list

UTF-8, one line per place, blank lines allowed, nothing else: there is no comment syntax.

```
AllergyIntolerance/criticality
AllergyIntolerance/code/**
AllergyIntolerance/reaction/note/text
Annotation/text
```

A line is a type (or `*`, any type), then `/step` for each step below it, then optionally `/**`.

- **A step** is a member's name as the document spells it: `valueQuantity` and `_birthDate` are each a member of their
  own. An array index is not a step: `reaction/note` matches `reaction/0/note`. An XML attribute is `@name`. An XML step
  outside the schema's target namespace carries the prefix the adapter's schema binds to that namespace:
  `POCD_MT000040.Patient/sdtc:raceCode`.
- **A type** is the name the adapter's source schema gives a structure. In a JSON Schema it is the key under
  `definitions` a node's `$ref` reaches: `AllergyIntolerance`, `Annotation`, `Bundle_Entry`. In an XML Schema it is the
  named type of the node's element, `POCD_MT000040.ClinicalDocument`; an anonymous type takes its element's name. The
  schema's names are the ones to write: a FHIR reaction is `AllergyIntolerance_Reaction`, not `AllergyIntolerance.reaction`.
- **A name for an id.** A line may be `Name = id`, and `Name` is then a type of the other lines:
  `AllergyConcernAct = 2.16.840.1.113883.10.20.22.4.30`. It names the id of an extension (its `url`) or a template.

## Matching

Nine rules. Each node has a type, and the lines of its type are read from it.

**1. A node that states what it is.** The crate's `bridge:pathOfTypeIdBelowNode`, given once or more, says where a node
states its identity, each written like a line of the list. FHIR's are `*/resourceType` and `Extension/url`; C-CDA's is
`*/templateId/@root`. A node holding that member is a node that states what it is, and its type is the value stated:
`ClaimResponse`; an extension's URL; a template's id; or the name the list gives that URL or id on a `Name = id` line.
Every other node's type is the name its schema gives it (`AllergyIntolerance_Reaction`, `Annotation`). The member that
states the identity is never counted.

**2. A node that states what it is is judged by its own lines, never by a line above it.** The field holding it
(`Bundle/entry/resource`, `contained`, `extension`) is not counted by itself and needs no line. A `/**` line stops at it.

**3. If the list has no line of that type, the node is one row**, named by what it states, and nothing inside it is
looked at.

```json
{
  "resourceType": "Bundle",
  "entry": [
    {
      "fullUrl": "urn:uuid:1",
      "request": {"method": "POST"},
      "resource": {"resourceType": "ClaimResponse", "outcome": "complete", "request": {"reference": "Claim/1"}}
    },
    {"fullUrl": "urn:uuid:2", "resource": {"resourceType": "Encounter", "status": "finished"}}
  ]
}
```

With the lines `Bundle/entry/**` and `ClaimResponse/outcome`, the entry's `fullUrl` and its own `request` are carried, and
the lines stop at each `resource`. The ClaimResponse is read by `ClaimResponse/...` lines: its `outcome` is carried and
its own `request` is a row. The list has no `Encounter` line, so the Encounter is the one row `Encounter`:

```
?place                 ?count  ?first
ClaimResponse/request  1       /entry/0/resource/request
Encounter              1       /entry/1/resource
```

**4. Inside a node whose type the list names**, each field is matched against that type's lines: `T/a/b` matches the
field `b` of `a` of a `T` node. A line that ends `/**` carries the field and everything inside it, down to but not into a
node that states what it is. A line without `/**` carries that field, and what is inside it is matched in its own right:
by longer lines of the same type (`T/a/b`), and, where the field's value has a named schema type of its own (a data
type such as `Annotation` or `Reference`), by that type's lines (`Annotation/text`). A longer line that goes on below a
field passes through it, and the field is read the same way. That is the only way a data type's line applies: inside a
field the list reaches, by being carried or passed through.

**5. A field no line carries or passes through is one row**, counted once however much is inside it, and named from the
nearest node above it whose type the list names.

**6. Lines only add.** A field is carried when any line that applies to it matches: there is no precedence and no line
that takes anything away. `AllergyIntolerance/code/text` beside `AllergyIntolerance/code/**` adds nothing.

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

Read with the list above: `criticality` is carried by its line, `code` and its `text` by `code/**`, and each note's
`text` by `AllergyIntolerance/reaction/note/text` and again by `Annotation/text`. `reaction` and each note are passed
through, because the longer line goes on below them, and the notes are reached, so `Annotation/text` is read from
them. Nothing else has a line: `patient`, `onsetString`, the reaction's `substance` and `manifestation` are each one
row, and `/patient/reference` is not looked at. The reaction's schema type, `AllergyIntolerance_Reaction`, is not in the
list, so `substance` is named from the AllergyIntolerance above it. Adding the line `AllergyIntolerance/patient`
would carry `patient` and match what is inside it in its own right: no line carries its `reference`, so that is the row
`AllergyIntolerance/patient/reference`. With only `Annotation/text` in the list, no note is reached, and `reaction` is
the one row `AllergyIntolerance/reaction`.

**7. C-CDA.** An element with one or more `templateId` roots is a node that states what it is. Its types are every
template name the list gives one of its ids, plus its schema type, and the lines of all of them apply (rule 6). A counted
field inside it is named from the first of its ids the list names. If the list names none of its ids, it is one row named by
its first id, and nothing inside it is looked at (rule 3), whatever the lines of its schema type say.

```xml
<ClinicalDocument>
  <templateId root="2.16.840.1.113883.10.20.22.1.1" extension="2015-08-01"/>
  <templateId root="2.16.840.1.113883.10.20.22.1.2" extension="2015-08-01"/>
  <code code="34133-9"/>
  <title>Summary</title>
  <effectiveTime value="20260101"/>
</ClinicalDocument>
```

```
CCD = 2.16.840.1.113883.10.20.22.1.2
POCD_MT000040.ClinicalDocument/code
CCD/title
*/templateId/@extension
```

The document states the US Realm Header's id and then the CCD's; the list names only the CCD's, so the CCD's lines and
the schema type's lines are both read: `code`, `title` and both templates' `@extension` are carried, and `effectiveTime`
is the row `CCD/effectiveTime   1   /ClinicalDocument/effectiveTime`. Had the list named neither id, the document
would be the one row `2.16.840.1.113883.10.20.22.1.1   1   /ClinicalDocument`.

**8. An extension inside an extension** whose URL is relative (`ombCategory`, `text` inside US Core race) is a field
of the outer one, and its `url` is its name. Its line and its row are the outer's name, then the inner URL, written
`<outer>/<inner url>`.

```json
{
  "resourceType": "Patient",
  "extension": [
    {
      "url": "http://hl7.org/fhir/us/core/StructureDefinition/us-core-race",
      "extension": [
        {"url": "ombCategory", "valueCoding": {"code": "2028-9"}},
        {"url": "text", "valueString": "Asian"}
      ]
    },
    {"url": "http://hl7.org/fhir/us/core/StructureDefinition/us-core-ethnicity", "valueString": "Not Hispanic"}
  ],
  "_birthDate": {
    "extension": [{"url": "http://hl7.org/fhir/StructureDefinition/data-absent-reason", "valueCode": "unknown"}]
  }
}
```

```
Patient/_birthDate/extension
UsCoreRace = http://hl7.org/fhir/us/core/StructureDefinition/us-core-race
UsCoreRace/text/**
DataAbsentReason = http://hl7.org/fhir/StructureDefinition/data-absent-reason
DataAbsentReason/valueCode
```

```
?place                                                            ?count  ?first
UsCoreRace/ombCategory                                            1       /extension/0/extension/0
http://hl7.org/fhir/us/core/StructureDefinition/us-core-ethnicity  1      /extension/1
```

The race extension is read by `UsCoreRace` lines, so its `text` is carried and its `ombCategory` is a row. The
ethnicity extension is one row named by its URL. `Patient/extension` is not written (rule 2); `Patient/_birthDate/extension`
is, because `_birthDate` is an ordinary field and no line would otherwise reach it; the extension inside it is a
`DataAbsentReason`, and its `valueCode` is carried.

**9. Nothing else.** A template's version (`templateId/@extension`) and `@xsi:type` are ordinary fields: an adapter
lists them with the lines `*/templateId/@extension` and `*/@xsi:type`.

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
