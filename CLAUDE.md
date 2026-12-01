# cascade-bridge-spec — Agent Context

The Cascade Bridge Specification: the contract every Cascade Bridge Adapter and
every Bridge follows. DRAFT; no compatibility is promised before a numbered v1.

## Documentation is a defect until proven otherwise

Anything that restates something else goes stale, so the default is to write
nothing. What something is and what it must do is carried, in this order, by:

1. **A name** that makes a comment unnecessary: a term, a field, a function, a file.
2. **Structure**: the crate, the directory layout, a shape's constraints.
3. **A test** whose name is the sentence and whose assertion is the specification.
4. **A shape's `sh:message`**, because a failing run prints it.
5. **Prose**, only for what none of the above can hold, and as short as it goes.

So:

- **No comment, docstring, `rdfs:comment` or `sh:description` that restates a
  name, a signature, a constraint or another file.** Rename instead. A term
  whose name says what it is needs no `rdfs:comment`; cardinality is the shape's.
- **No reasoning in files.** Why a change was made goes in the commit message.
- **Deleting prose is always in scope**, in any change, and preferred to editing it.
- **A behaviour this repository cannot run** (a Bridge's) is specified by vectors
  under `fixtures/` first, and by the shortest normative sentence only where a
  vector cannot say it.

## The guidelines

- **Standards, not inventions**: RO-Crate 1.2 and its profiles, W3C `mf:`,
  SHACL, EARL, SKOS, Enterprise Integration Patterns.
- **Which versions run together is OpenStack's Zuul model**
  ([gating](https://zuul-ci.org/docs/zuul/latest/gating.html),
  [job configuration](https://zuul-ci.org/docs/zuul/latest/config/job.html),
  [queues](https://zuul-ci.org/docs/zuul/latest/config/queue.html)), followed as
  closely as practical. A departure from it, forced or chosen, is named in
  [`compatibility.md`](compatibility.md) with what someone must do by hand
  instead, or it is not taken.
- **A breaking change is handled by that model, not by a transitional path.**
  Before a numbered v1, nothing here grows a second accepted form to keep a
  default branch green: each work pull request names the others it needs on a
  `Depends-On:` line, and they merge in the order those lines set. What that
  costs while they are all open is in [`compatibility.md`](compatibility.md).
  A default branch is red between the first merge and the last.

## Conventions

- Conventional commits: `feat(spec): ...`, `docs: ...`, `fix(shapes): ...`.
- In a `<input>/refused/<kind>` name, `<kind>` is the
  spec kind of `engine/library-result.schema.json`, `documentFailure` and so on; a
  writer maps its host's own name to it (a Node host's `document` is `documentFailure`).
- A pull request description never puts a closing keyword (`closes`, `fixes`,
  `resolves`) before an issue it does not close: GitHub closes it whatever the
  rest of the sentence says.
