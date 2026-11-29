# Fixtures

A file with a role, a file copied from elsewhere and a dataset an adapter references each have an entry in the
crate ([what the crate lists](../README.md#what-the-crate-lists));
[`../profile/must/`](../profile/must/) checks what each carries.

- **A copied file's `sha256`** is recomputed over the committed bytes. A publisher's own digest
  is recorded beside it under its own term, never merged into it.
- **A copied file is never edited**: replace it from its source and restate
  its digest and size in the same commit. Keep line-ending normalisation and
  save-time trimming off it in `.gitattributes` and `.editorconfig`.
- **What is not known about a file's provenance is recorded as not known.**
- **A dataset too large to commit is referenced** by a dated release file, never
  a "latest" pointer.

```
fixtures/in/<mf:name>.<ext>       the source document
fixtures/expected/<mf:name>.ttl   the graph it must produce
fixtures/findings/<mf:name>.tsv   the notes it must produce, for a test about a note
```

[`../../fixtures/synthetic-adapter/`](../../fixtures/synthetic-adapter/) is a
package laid out this way.

## Notes, and the file that lists them

Beside its graph, a conversion writes a note, a finding, for each place the source says something the graph cannot: a
gap of the adapter's scheme, a rule of the source schema the input broke, a path no entry of the accounting names. A
test compares notes only when it is about one, and then it names a rows file with one line for each note. A test that
names none compares none, so a mapping that gains a note changes the rows files of the tests about that note and no
other ([`manifest.md`](manifest.md) says which tests those are).

This is the rows file of the input `{"kind": "record", "accession": "EX000202", "version": 1, "label": "[redacted]"}`,
whose label the mapping does not write and the findings query reports:

```
?body	?record	?at	?value
<https://example.org/synthetic-adapter/v1#a-label-the-source-withheld>	""	"/label"	"[redacted]"
```

Its one row says: a note of the gap `a-label-the-source-withheld` (`?body`), about the record at `""` (`?record`, the
whole document, as a JSON Pointer writes it), at `/label` inside the record (`?at`), whose value is the string
`[redacted]` (`?value`). The cells are separated by tabs.

- **The file** is UTF-8, tab-separated, a line feed ending each line, no empty line and no comment. Line 1 is exactly
  `?body`, `?record`, `?at` and `?value`, tab-separated, with `?count` after them where a row has one. A row has as many
  cells as the header, so a row whose last cells are empty keeps its tabs.
- **`?body`** is the IRI in angle brackets, written in full (no prefix, no relative IRI), of the note's body: a gap of the
  adapter's scheme, or one a Bridge writes itself (a rule of the source schema, a `sh:` constraint component,
  `bridge:predicateNotDeclared`, `cascade:SourcePathNotAccounted`).
- **`?record`** is required, in double quotes: the address of the record as the finding writes it, an XPath for an XML
  source and a JSON Pointer for a JSON one. `""` is the pointer of the whole document, and a finding about an XML
  document selects its document element.
- **`?at`** is empty where the note has no more precise place, or in double quotes: the address inside the record,
  relative to it.
- **`?value`** is empty where the note has no value, or the value as N-Triples writes a term: `"x"` is a string,
  `"1234567893"^^<http://hl7.org/fhir/sid/us-npi>` a typed value with its datatype IRI in full, `"bonjour"@fr` a string
  with a language, `<urn:example:somewhere>` an IRI. Terms are compared whole: `"6"` is no `"6"^^<http://www.w3.org/2001/XMLSchema#integer>`,
  and neither is an IRI. A bare `6` is refused.
- **`?count`** is empty, or the number of nodes that stand at the path, written bare, from 2: a path that stands once has no
  count, and a `1` reads as none.
- **A quoted string** writes a tab as `\t`, a newline as `\n`, a carriage return as `\r`, a quote as `\"` and a
  backslash as `\\`, and every other character as it is.
- **The rows are a multiset.** Their order does not matter; a note written twice is two rows, and a row listed twice for
  a note written once fails the test. Two addresses are equal when they select the same one node of the input, so any
  XPath or pointer that selects the node will do, and one that selects no node, or more than one, fails.
- **A row holds no severity**: it follows from the gap, the `sh:resultSeverity` its concept declares in the adapter's gap
  scheme or `sh:Info`, and a Bridge refuses a note its findings query or the gap scheme writes at another (a note a Bridge
  writes itself is held to the same, so a test with no rows file is not). It holds no `sh:resultPath` and no
  `sh:focusNode` either, so a note about the output's shapes is listed by its body and record alone. A note with a
  predicate besides these columns cannot be a row, and a Bridge refuses to write one.

A Bridge that offers `convert <adapter> <document> --finding-rows <file>` writes the file for a document, sorted so that
a rewrite changes only what changed. The Cascade Bridge's native command and its Node host both take the flag and write
the same bytes, so the file can be made on any machine; read it before committing it, because it says what the
conversion writes, not what it should ([`../../engine/command.md`](../../engine/command.md)).
