# cascade-bridge-spec — Agent Context

What is the same for every Cascade adapter and every runtime that loads one, and the checks that test them together.
DRAFT; no compatibility is promised before a numbered v1.

## The rules

- **Ask of every item: does a pod or a person need this to be the same everywhere?** If not, it belongs in the
  converter's or an adapter's own repository, and this one links to it.
- **Say it once.** How a table is read is the converter's code and vectors; what a mapping carries is the adapter's
  tables and tests. Nothing here restates either.
- **Documentation is a defect until proven otherwise.** A name, a structure or a test carries a fact before prose
  does. Deleting prose is always in scope.
- **No reasoning in files.** Why a change was made goes in the commit message.
- **Which versions run together is OpenStack's Zuul model.** A departure is named in
  [`compatibility.md`](compatibility.md) with what someone does by hand instead.
- **A breaking change lands as paired pull requests, not by a transitional path.** Nothing here grows a second
  accepted form to keep a default branch green.

## Conventions

- Conventional commits: `feat(spec): ...`, `docs: ...`, `fix(tool): ...`.
- A pull request description never puts a closing keyword (`closes`, `fixes`, `resolves`) before an issue it does not
  close.
- The checks a pull request must pass are required status checks by name: do not rename a job.
