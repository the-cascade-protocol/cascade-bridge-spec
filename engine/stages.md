# Engine stages

The stages a Bridge runs around an adapter's mapping, named by their Enterprise
Integration Pattern (Hohpe and Woolf, 2003). The Bridge owns the stages; the
adapter contributes data to them through these terms.

| stage | Enterprise Integration Pattern | the adapter contributes |
|---|---|---|
| read and chunk | **Splitter** | `bridge:elementNameOfEachRecord`, `bridge:jsonPathOfEachRecord`, `bridge:elementNameBreakingText`, `bridge:liftsPositionAmongSameNamedSiblings` |
| transform | **Message Translator** | `bridge:mapping`, `bridge:table`, `bridge:recordTableQuery` |
| Cascade RDF as target | **Canonical Data Model** | `bridge:vocabulary`, `bridge:cascadeVocabularyRepository`, `bridge:vocabularyFile` |
| link records | **Aggregator** | `bridge:documentTableQuery`: a link within one source record is a name the mapping mints, and to any other record, in the document or not, that record's computed name |
| name versions, write arrivals | **Message History** | each version, linked to its record by `prov:specializationOf`, and the source's version metadata on its arrival |
| check, validate | **Message Validator** | `bridge:sourceSchema`, `bridge:documentSchema` |
| findings | **Invalid Message Channel** | `bridge:findingsQuery`, and a mapping's refusals: `bridge:gap`, `bridge:at` |
| re-import as no-op | **Idempotent Receiver** | nothing: a pod writer's re-import checks (the same document, the same source version, the same version as the current one) make it one |
| vendor quirks | **Normalizer** | a normalising pass per vendor, where the format has vendors |

- **Validation reports; it never refuses.** A source record that fails its
  schema is a finding, and the record still goes through.
- **`bridge:detectQuery` reports; it never routes.** A Bridge runs every source
  record whatever it answers. Choosing among adapters is the caller's, holding
  that answer.
- **A schema's `xs:include` and `xs:import` resolve against the schema's own
  IRI**, through the host, and only to files in the adapter package, except that
  an `xs:import` of the XML namespace (`http://www.w3.org/XML/1998/namespace`)
  or of XLink (`http://www.w3.org/1999/xlink`) whose `schemaLocation` is absent
  or names no file in the package, W3C's own address included, resolves to the
  Bridge's own copy of that W3C schema. Nothing is fetched.
- **A JSON Schema's IRI may carry a fragment**, a JSON Pointer
  ([RFC 6901](https://www.rfc-editor.org/rfc/rfc6901), fragment form): records
  are validated against the subschema it names, its `$ref`s resolved against
  the whole schema document. An XSD's IRI carries none.
- **A JSON Schema's `$ref` resolves as its draft says**, against the schema's
  `$id` or, where it declares none, its own IRI, and only within the schema or
  to files in the adapter package. Nothing is fetched.
- **A version's name is the Bridge's**, never the adapter's.
- **A Bridge's graph is a function of the document and the facts supplied with
  it**, and of nothing a pod holds.
- **A reference to a record not in the document is its computed name**, which
  resolves when that record arrives. Nothing is dropped.
- **A format has one adapter**, with vendor quirks as data, never one adapter per vendor.

Not settled: what Core contains.

## Versions

A mapping writes a record's version as an IRI with no fragment, the subject of
exactly one `prov:specializationOf`, whose object is the record's name, and each
node nested in the version as that IRI, `#` and a fragment built from the
node's position. The version's content is every triple whose subject is the
version or a node nested in it. It holds no blank node and names no other
version.

A Bridge names a version by the Cascade vocabulary's `cascade:VersionNamingRule`
([`sparql.md`](sparql.md#naming-a-record)), a nested node's IRI included, over
the content as the mapping wrote it, before any store round trip, and writes the
mapping's graph with the version's name in place of its IRI in the same way. A
Bridge must reproduce the vectors in [`../fixtures/versioning/`](../fixtures/versioning/).

A source record's graph holds at most one version of a record. Where a mapping
writes more than one, as it does for C-CDA records that share a name, a Bridge
keeps the one whose name is least by code point and, of those with that name, the
one whose IRI as the mapping wrote it is least. It drops every other, with its
content, every node the mapping linked to it by `bridge:arrivedAs`, every triple
naming it or a node nested in it, and every blank node only what it drops reaches,
and reports each one dropped as a finding: `bridge:versionNotKept` as its body, the kept
version's name as its `sh:value`, and `sh:Warning` as its `sh:resultSeverity`. It
is addressed under the record's selector. A selector stands under the record's
where it begins with the record's followed by `/`. Where the mapping wrote on the
dropped version's arrival an `oa:hasSelector` whose `rdf:value` stands under the record's, the
finding is refined by the least of them by code point: an XPath by what follows
the record's selector and `/`, a JSON Pointer by what follows the record's
selector, its `/` included. Otherwise it carries no refinement.

## Facts supplied with a document

A caller supplies facts about a document as Turtle, to `convert`
([`library.md`](library.md)) or as an entry's `bridge:facts`, stating them of `bridge:thisDocument`
and `bridge:thisImport`. A Bridge reads what is stated of those two, of the act that generated the document, of that act's
associations and the agents they name, and of the agents the document is attributed to; a fact stated of any other node is
never read. Of the document they may state `cascade:serverBaseUrl`, `pav:retrievedFrom`, `pav:retrievedOn`,
`prov:wasGeneratedBy`, `prov:wasAttributedTo`, `cascade:authenticatedPatient`, `cascade:authenticatedAsProxy`,
`cascade:sourceFormatVersion`, never what a Bridge computes (`bridge:sha256`) and never a role on a
`prov:qualifiedAttribution`: a role is stated on an association of the generating act. Of the document they may also state when its source answered,
`cascade:answeredAsOf`, at most one `xsd:dateTime`, and the classes of record its
source answered a search for, `cascade:answersForRecordClass`, or refused one for,
`cascade:refusedForRecordClass`, each an IRI. A record's dataset holds them ([`sparql.md`](sparql.md#running-an-adapter)).

## What a Bridge writes after the mapping

A Bridge's graph for a document is the union of its records' graphs, each
version named, and:

- **the document**: its SHA-256 as its name, `a prov:Entity`, and every
  supplied fact, with that name in place of `bridge:thisDocument` and
  `cascade:serverBaseUrl` normalised;
- **the import**: a blank node, `a prov:Activity`, `prov:used` the document,
  every supplied fact with that node in place of `bridge:thisImport`, and a
  `prov:qualifiedAssociation` whose `prov:hadPlan` is a blank node `a
  prov:Plan` with the adapter's `identifier` as its `rdfs:label` and its
  `version` as its `pav:version`, and whose `prov:agent` is a blank node `a
  prov:SoftwareAgent` naming the Bridge's release by `rdfs:label` and
  `pav:version`;
- **each version's arrival**: one blank node carrying every triple the mapping
  wrote of a node it linked to that version by `bridge:arrivedAs`, and
  `bridge:arrivedAs` the version's name, `prov:wasDerivedFrom` and `oa:hasSource` the document,
  `prov:wasGeneratedBy` the import and, where the mapping wrote none,
  `oa:hasSelector` the source record's selector, as a finding's target carries
  it ([`sparql.md`](sparql.md)). A mapping
  writes there the source's own version metadata: its version id as
  `pav:version`, a plain string, and when it was last updated as
  `pav:lastUpdateOn`, an `xsd:dateTime` in the source's text as written, where the
  source states a date-time and its time zone, and nothing where it states less. For a record it finds inside the source record, as a FHIR
  contained resource is, it writes there `oa:hasSelector`, a selector of the
  kind the record's is, whose `rdf:value` is the one that record would have as a
  source record of its own:
  `/entry/0/resource/contained/0` under `/entry/0`, and, in a C-CDA, an
  observation inside an act inside the second `entry` of the third section,
  `/ClinicalDocument/component[1]/structuredBody[1]/component[3]/section[1]/entry[2]/act[1]/entryRelationship[1]/observation[1]`,
  each step written in its namespace and counted among its same-name siblings
  as [`sparql.md`](sparql.md) writes a selector.

A mapping may also write, of the document's name, `prov:wasGeneratedBy` an act,
a blank node with no `rdf:type`, whose `prov:qualifiedAssociation` names one `prov:agent` and one `prov:hadRole`,
and `prov:wasAttributedTo` for an author or custodian: a C-CDA's or a FHIR document's
custodian and author organizations, each a record the mapping names, in
`cascade:CustodianRole` or `cascade:AuthorRole`. A Bridge writes these beside the
supplied facts, and an association they hold in the same role replaces neither.

[`../fixtures/synthetic-adapter/fixtures/expected/example-0001.ttl`](../fixtures/synthetic-adapter/fixtures/expected/example-0001.ttl)
is a whole document's graph.
