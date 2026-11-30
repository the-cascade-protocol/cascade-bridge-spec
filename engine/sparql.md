# The `sparql-1.1` profile

What a Bridge offering `bridge:sparql-1.1` does: lift XML or JSON to RDF, and
run an adapter's SPARQL 1.1 queries over the lift. A Bridge must reproduce the
vectors in [`../fixtures/lift/`](../fixtures/lift/).

## The lift

The lift turns one node of a document, the lift root, and everything under it
into triples in the shape of SPARQL Anything's Facade-X. Every node is a blank
node, and the lift root is also typed `http://sparql.xyz/facade-x/ns/root`.

The adapter's `bridge:sourceMediaType` says which lift applies: the XML lift to
`application/xml`, `text/xml` and a media type with the `+xml` suffix, the JSON
lift to `application/json` and a media type with the `+json` suffix
([RFC 6839](https://www.rfc-editor.org/rfc/rfc6839)).

### XML

- **An element** is a node typed with an IRI naming it: its namespace IRI
  followed by its local name, or `http://sparql.xyz/facade-x/data/` followed by
  its local name when it has no namespace.
- **An attribute** is a triple from its element's node, whose predicate names
  the attribute the way an element's type names the element, and whose object
  is the attribute's value as a plain string literal. A namespace declaration
  is not an attribute.
- **An element's children**, elements and text in document order, are the
  objects of `rdf:_1`, `rdf:_2`, … from its node. A text child is a plain
  string literal holding its characters verbatim.
- **An element's position among its same-named siblings**, where the adapter's
  `bridge:liftsPositionAmongSameNamedSiblings` is `true`, is a triple from the
  node of every element but the lift root whose predicate is
  `bridge:positionFromOneAmongSameNamedSiblings` and whose object is an
  `xsd:integer`, the position a step of a record's selector carries
  ([below](#running-an-adapter)), so that the only element of its name is 1.
- **Dropped:** a text child made only of whitespace, comments, processing
  instructions, the document type declaration and the XML declaration. What is
  dropped takes no number. Whitespace is XML's `S` production, and no other
  character.
- **An element's text content**, where it holds a character other than
  whitespace, is a triple from its node whose predicate is
  `https://dom.spec.whatwg.org/#dom-node-textcontent` and whose object is a
  plain string literal: every text under the element, at any depth and
  whitespace-only text included, joined in document order, as the DOM's
  [`textContent`](https://dom.spec.whatwg.org/#dom-node-textcontent) and
  XPath's string-value give it.
- **An element's text with element breaks**, where the adapter names one or
  more `bridge:elementNameBreakingText` and the element's text content holds a
  character other than whitespace, is a triple from its node whose predicate is
  `bridge:textWithElementBreaks` and whose object is a plain string literal,
  built from the element's text content. A *break* stands at the start tag and
  at the end tag of every element under it whose local name, in any namespace
  or none, is one the adapter names, an empty element's one tag standing for
  both. The breaks cut the text content into runs: the text from the start or
  a break up to the next break or the end. Each run is normalised as XPath's
  [`normalize-space`](https://www.w3.org/TR/xpath-functions-31/#func-normalize-space)
  does, whitespace at either end removed and every other sequence of whitespace
  replaced by one space. The value is the runs that are not empty, in document
  order, joined by one line feed (U+000A): no line feed stands at either end,
  and two never stand together. With `td` and `tr` named,
  `<tr><td>A</td> <td>B</td></tr>` holds `"A\nB"`; with `sup` not named,
  `m<sup>2</sup>` holds `"m2"`. An element's text content and its text with
  element breaks are both written, the one for reading a single element's text
  exactly, the other for reading a passage of many.
- **An attachment in base64**, an element whose `representation` attribute is
  `B64`, as HL7 V3's `ED` writes one, also carries
  `bridge:textDecodedFromBase64`, a plain string literal of its octets decoded,
  where: its `mediaType` attribute is absent (V3's `text/plain`) or names the
  type `text` with no `charset` parameter other than `UTF-8`; it has no
  `compression` attribute; its `charset` attribute is absent or `UTF-8`; and its
  own text children, joined in document order with every whitespace character
  removed, are base64 of octets that are UTF-8. The text of an element inside
  it, such as V3's `thumbnail`, is not its data.
- **Base64** is decoded only where, once whitespace is removed, it is in the
  canonical form of
  [RFC 4648 section 4](https://www.rfc-editor.org/rfc/rfc4648#section-4):
  padded with `=` to a multiple of four characters, with no character outside
  its alphabet and no bit set in the unused bits of its last character. Base64
  in any other form, unpadded, URL-safe or with bits set there, is not decoded. Nothing is
  decoded where no character is left once whitespace is removed: an attachment with
  no data, or whose data is in a child such as `thumbnail` or `reference`, has no
  `bridge:textDecodedFromBase64`, not an empty one.
- **A media type's** type and the name and value of its `charset` parameter are
  compared in any case; whitespace around its type and around a parameter's
  name and value is ignored, and a parameter's value may be quoted. A
  `charset` attribute is `UTF-8` in any case and nothing else.

### JSON

The JSON lift reads a JSON text ([RFC 8259](https://www.rfc-editor.org/rfc/rfc8259))
in UTF-8 whose value is an object or an array, and lifts nothing from any other
document, one beginning with a byte order mark or escaping a lone surrogate
among them.

- **An object or an array** is a node, and is typed only where it is the lift
  root.
- **A member** is a triple from its object's node, whose predicate is
  `http://sparql.xyz/facade-x/data/` followed by the member's name, and whose
  object is the member's value. A name an object repeats is lifted once for
  each member carrying it.
- **An array's items**, in order, are the objects of `rdf:_1`, `rdf:_2`, …
  from its node.
- **A string, a number, `true` and `false`** are each a plain string literal:
  a string's characters with its escapes decoded, and a number, `true` and
  `false` as the document writes them.
- **`null`** is lifted as nothing, and takes its number among an array's items.
- **An empty object or array** is a node with no triples from it.
- **An attachment in base64**, an object whose `contentType` and `data` members
  are strings, as FHIR's `Attachment` writes one, also carries
  `bridge:textDecodedFromBase64` where its `contentType` names the type `text`
  with no `charset` parameter other than `UTF-8`, and its `data`, with every
  whitespace character removed, is canonical padded base64, as above, of octets
  that are UTF-8. Whitespace is removed and nothing else is forgiven.

A name, an element's, an attribute's or a member's, is appended to its IRI as
its own characters, each one outside
[RFC 3987's `iunreserved`](https://www.rfc-editor.org/rfc/rfc3987#section-2.2)
percent-encoded as its UTF-8 octets.

## What is lifted

**A mapping and a findings query** run over one source record at a time, lifted
with the record as the lift root: nothing outside the record is lifted.

A record of an XML document is an element whose local name is the adapter's
`bridge:elementNameOfEachRecord`, in any namespace or none; a record inside
another is not specified.

The names of the elements that break an element's text are the adapter's
`bridge:elementNameBreakingText`, each a local name, the same under every
envelope the adapter declares. An adapter that names none gets no text with
element breaks; the JSON lift reads none.

A record of a JSON document is an object the `bridge:jsonPathOfEachRecord` of
the envelope it is read in selects, in document order; a value it selects that is
not an object is no record. That path is a query of
[RFC 9535 JSONPath](https://www.rfc-editor.org/rfc/rfc9535) made only of `$`
followed by any sequence of child segments, each a name selector, written
`.name` or `['name']`, or the wildcard `[*]`: `$` is the document's value
itself, and `$.entry[*]` each item of its `entry` member.

**The detect query** runs over the document's *envelope skeleton*: the lift of
the whole document, with the document element as the lift root, except that
every record is lifted with its type triples, its place among its parent's
children and its attributes, and of its children only each element with no
element child and no text child the lift keeps: that element's place among the
record's children, numbered as the whole lift numbers it, its type triples and
its attributes. A record that is the document element is lifted in the same way.
A Bridge reading the document as a stream keeps or drops a record's child when
it reads the child's first child the lift keeps, or its end tag.

The envelope skeleton of a JSON document is the lift of the whole document,
except that every record is lifted with its place among its parent's members or
items and its members whose value is a string, a number, `true` or `false`, and
without its members whose value is an object or an array. A record that is the
document's value is lifted in the same way.

An envelope skeleton holds no element's text content, no text with element
breaks, no position among same-named siblings and no attachment's decoded text.

## Envelopes

A document is read in one of the adapter's envelopes: under `test`, the one its
entry names; under `convert`, as [`library.md`](library.md) says.

An envelope *admits* an XML document whose document element's local name is its
`bridge:docRootElementName`, and a JSON document whose value is an object with a
member named its `bridge:docRootMemberName`, whose value, where the envelope
names a `bridge:docRootMemberValue`, is a string, number, `true` or `false` the
lift writes as that value.

## Naming a record

A record, a version and a document are named by the Cascade vocabulary's naming
rules, and a Bridge and an adapter must reproduce the vocabulary repository's
naming vectors, [`tests/vectors/naming/`](https://github.com/the-cascade-protocol/cascade-vocabulary/tree/main/tests/vectors/naming), as
[`executing.md`](executing.md) says. A Bridge normalises a supplied
`cascade:serverBaseUrl` as those vectors do, and refuses facts supplying one they
refuse as `bridge:factsFailure`. A document's SHA-256 is written `ni:///sha-256;`
and the digest of its bytes in unpadded base64url
([RFC 6920](https://www.rfc-editor.org/rfc/rfc6920)).

## Running an adapter

A Bridge refuses to prepare an adapter one of whose queries holds a `SERVICE`
pattern anywhere or a `FROM` or `FROM NAMED` clause, and fetches nothing.

A Bridge joins the values of a `GROUP_CONCAT` whose group reads a subquery with
an `ORDER BY` in that order; rows that tie on every `ORDER BY` expression may be
joined in any order.

A Bridge runs every source record of a document whatever the adapter's
`bridge:detectQuery` answers, and reports the answer.

For each source record of a document, in document order, a Bridge:

1. lifts the record into the default graph of an empty dataset;
2. loads every `bridge:table` declared `text/turtle` into the same default
   graph. No other table format is specified;
3. loads into the same default graph the facts supplied with the document,
   with `cascade:serverBaseUrl` normalised, `bridge:thisDocument bridge:sha256`
   the document's SHA-256, and `bridge:thisRecord bridge:selector` the
   `rdf:value` of the record's selector;
4. loads into the same default graph the document table: the RDF merge, over
   every record of the document, of the graph each `bridge:documentTableQuery`
   constructs over that record's dataset as the steps before this one leave it;
5. adds to the same default graph the graph each `bridge:recordTableQuery`
   constructs over that dataset as the steps before this one leave it, a blank
   node of the dataset the query copies staying that node. Those triples are in
   this record's dataset alone, and reach its graph or its findings only as a
   mapping or a findings query constructs them;
6. runs every `bridge:mapping`, a CONSTRUCT, over that dataset. The record's
   graph is the union of their results, less every refusal: a blank node a
   mapping writes with `bridge:gap`, at most one `bridge:at`, a literal, and
   at most one `sh:value`, and nothing else, and that is the object of no
   triple. A refusal is taken out before versions are named and never
   reaches the graph. A mapping that writes `bridge:gap` on a named node,
   any other triple on a refusal, a refusal as the object of a triple, or
   `bridge:at` on a node with no `bridge:gap` is an adapter error: the
   conversion stops with a message naming the mapping.
   Where the caller asks for the findings, each refusal is one, as a
   `bridge:findingsQuery` would construct it: its `bridge:gap` as the body,
   its `bridge:at` as the `rdf:value` of the selector inside the record, or
   none, the record itself, where it has none, and its `sh:value`;
7. runs, where the caller asks for the findings, every `bridge:findingsQuery`,
   a CONSTRUCT, over the same dataset. The
   record's findings are the union of their graphs, with `bridge:thisRecord`
   replaced by the document IRI ([`library.md`](library.md)) — under `test`,
   the entry's `bridge:input` as [`executing.md`](executing.md) resolves it —
   and each annotation's selector moved under that
   record's own selector as its `oa:refinedBy`. Each annotation gets a selector
   of its own, and an annotation whose query constructed none is about the
   record itself: its target carries the record's selector and no
   `oa:refinedBy`.

A finding a `bridge:findingsQuery` constructs, and a refusal's, whose body is
its `bridge:gap`, carries as its `sh:resultSeverity` the one the gap concept
its body names declares, and `sh:Info` where that
concept declares none, where its body is no concept of the adapter's
`bridge:gapScheme`, or where it carries no body.

A path is the element and attribute names from the record element down to the
node, the record element first, separated by `/`, an attribute's last step
written `@name`, no step carrying a position. A step names a node in no
namespace by that name, and one in a namespace by `*[local-name()='…' and
namespace-uri()='…']`, an attribute's after its `@`. The record element itself
is no path. A path is as the record writes it, the form of the envelope it was read in.

In a JSON record, a path is the names of the members from the record down to the
node, each written as a JSON Pointer reference token after a `/`, `~` as `~0`
and `/` as `~1`. An array is no node of a path: its items stand at its path, so
no step carries a position. `null` stands at no path, and the record itself is
no path. The nodes of a JSON record are in document order, an object before
what it holds.

A gap's kind is the `skos:broader` its concept declares in the adapter's
`bridge:gapScheme`. One a crate names and a Bridge cannot read or parse is an
error.

Each annotation a findings query constructs targets a blank node written for
that one annotation, `[ oa:hasSource bridge:thisRecord ]`; a query says the
record itself by constructing no selector on it. A name, one labelled blank node
two annotations share, and a variable bound to a node the lift already holds are
each one node for more than one finding, so which selector standing on it
belongs to which finding is unrecoverable.

A record's selector is an XPath selecting the record, and a refinement is an
XPath relative to the record, selecting one node of it. A record's selector is
written `/` and the document element's step, then, for each element from the
document element's child down to the record, `/`, its step and `[n]`, its
position from 1 among its parent's element children of its name in its
namespace. A step names an element as a path's step does.

In a JSON document, a record's selector is an `oa:FragmentSelector` whose
`dcterms:conformsTo` is `<https://www.rfc-editor.org/rfc/rfc6901>` and whose
`rdf:value` is a [JSON Pointer](https://www.rfc-editor.org/rfc/rfc6901), in its
URI fragment identifier representation without the `#`, selecting the record
from the document's value; a refinement is one of the same form, relative to
the record. A pointer through a name its object repeats selects more than one
node. Where a finding selects the document element, in a JSON document it
selects the document's value, by the empty pointer.

An address a Bridge writes that selects no node, or more than one, carries
`bridge:addressNotOneNode` as its body, the address as written as its
`sh:value`, and `sh:Violation` as its `sh:resultSeverity`. It selects the
document element, refined no further, once for each distinct address a
findings query wrote for one record. An address a Bridge builds from a walk it
made itself, a record's selector among them, names the node that walk stood on
and is not followed. The finding whose address it is stands, and a Bridge
refuses nothing for it. A Bridge running an adapter's test refuses an expected
findings file holding such an address, so no oracle carries
`bridge:addressNotOneNode`: an adapter whose mapping writes an address its own
input does not resolve to one node fixes the address, and the body is what a
Bridge writes on a caller's document.

A finding a Bridge makes about the document rather than about a record selects
the document element, and is refined under it as a record's finding is refined
under the record.

A finding about a source document breaking its schema carries as its body the
anchor of the rule broken, in the XML Schema Recommendation that defines it,
read from the validator's code up to its first dot: `cvc-complex-type.2.4` is
`https://www.w3.org/TR/xmlschema-1/#cvc-complex-type`. A code neither Part
names carries `bridge:schemaRuleUnnamed`. Which Part defines a rule is not a
choice: a body naming the other Part is wrong. Each rule a node breaks is a
finding of its own, refined to that node.

A finding about a JSON document breaking its JSON Schema carries as its body the
anchor of the section defining the keyword it fails, in the validation
specification of the draft the schema's `$schema` names: under draft-06,
`required` is
`https://datatracker.ietf.org/doc/html/draft-wright-json-schema-validation-01#section-6.17`.
Draft-06 is the only draft specified, and `format` is not asserted. A keyword
that fails only because a keyword of a subschema it applies fails, as `allOf`,
`$ref`, `properties` or `items` do, is not the finding: that keyword is, at the
node it fails at. `anyOf`, `oneOf`, `not` and `contains` fail as themselves.
Each failure is a finding of its own, refined to the node it fails at, and no
further where that node is the record or the document's value.
