# Compatibility between the converter, adapters, the vocabulary and runtimes

**Nothing pins one repository to a commit or a build of another.** Each is tested against the others' default branch,
and a change across them lands as pull requests paired by lines in their descriptions.

## Paired pull requests

- **`Depends-On: <pull request URL>`**, on a line of its own, says: that pull request merges first. The run tests this
  pull request with that one, and the merge gate holds this one until that one has merged.
- **`Tested-With: <pull request URL>`** is the converter's. An adapter is built on the converter, so the adapter's
  pull request merges after it and the converter's cannot say `Depends-On:`. The converter's CI runs each adapter's
  `sh adapter.sh check` on the converter under test, at the adapter pull request this line names, else at the adapter's
  default branch.

A change to the converter that adapters and a runtime must follow is then: the adapter pull requests each
`Depends-On:` the converter's, the converter's names them `Tested-With:`, and the runtime's `Depends-On:` the
adapters'. They merge in that order.

## The merge gate

A pull request merges only once every pull request it names on a `Depends-On:` line has merged, or names it back,
directly or through others, and has passed every check but its own merge gate. A cycle merges only once every pull
request it names outside itself has merged. While a member's checks are still running and none has failed, the gate
waits.

## The compatibility check

A **runtime** is a repository holding `cascade-runtime.json`, which names its vocabulary and each adapter by
repository. Its `compatibility.json` names its hosts:

```json
{
  "@context": "https://ns.cascadeprotocol.org/bridge/v1-draft/compatibility.jsonld",
  "host": [
    { "name": "node", "setup": ["npm", "ci"], "command": ["node", "conformance.mjs"] }
  ]
}
```

A **repository a runtime reads**, the vocabulary or an adapter, may commit one naming the runtimes it must pass with:

```json
{
  "@context": "https://ns.cascadeprotocol.org/bridge/v1-draft/compatibility.jsonld",
  "mustPassWith": ["https://github.com/example-org/example-runtime"]
}
```

The keys are [`vocab/compatibility.context.jsonld`](vocab/compatibility.context.jsonld), each a `bridge:` term in
[`vocab/bridge.ttl`](vocab/bridge.ttl).

A run picks each repository the runtime names. On each host it runs `setup` once, then `command` with
`--report <file>` and a `--folder <repository>=<folder>` for each repository `cascade-runtime.json` names, written as
that file writes it. A repository under test that names the runtime is handed in for the one of its name, so its
checkout folder carries the repository's name. The command holds no token: `CASCADE_PULL_REQUESTS` gives it the path
of a JSON file holding every pull request the run read, which is how a runtime picks an adapter's build
([`adapter/`](adapter/README.md#how-a-runtime-picks-a-build)).

### The report

The command writes an EARL report as Turtle: one `earl:Assertion` for each test, with `earl:test` the test's IRI,
`earl:subject` the runtime, and an `earl:result` carrying the `earl:outcome`. The report holds when it records an
outcome and every outcome is `earl:passed`, `earl:cantTell` or `earl:untested`. **A host on which it does not hold
blocks the merge.** The command's exit status is not relied on.

## Which version of each repository a run uses

Picked when the run starts:

- the open pull requests reached by `Depends-On:` lines, from the description of the pull request under test and then
  from each named pull request's own, each merged into the branch it targets;
- otherwise the branch named like the branch the run is on: the branch the pull request under test targets, or the
  one a push, manual or scheduled run is on;
- otherwise the default branch.

An open pull request from a fork stops the run wherever a `Depends-On:` line reaches it: its head is code the
repository did not push, so it is never followed, merged in or installed. To test a fork's change, a maintainer pushes
its branch to the repository and names that pull request.

A run started by hand on a branch other than the default one has the first open pull request whose head is that
branch as its pull request under test.

The repository under test is the checkout of the pull request under test, with the head of each pull request of that
repository it names on a `Depends-On:` line, and each one those name there in turn, merged into it in the order of
their numbers. A pull request of that repository reached only through another repository's is not merged in and is
listed as not used: to test pull requests of one repository together, name each other directly. One that cannot be
merged in fails the check, naming it.

A local run uses every sibling checkout as it is on disk, uncommitted edits included.

Every repository a run reads must be public, and every read of GitHub's API is made with the job's token.

## A repository that installs another's package or reads its files

A repository picks what it reads of another in one step, `.github/actions/pick`. Files are picked as above. A package
is the build of the producer's open pull request a `Depends-On:` line names, as that pull request's run at its head
made it, else the newest build of the producer's default branch.

A build of a commit of a default branch is the release `build-<commit>`, or an asset of the release `package-builds`
whose name carries `-commit-<commit>`. A pull request's build is the `package` artifact of its newest run at its head.
Each is checked against GitHub's digest and the integrity the release's notes give.

```yaml
- id: vocabulary
  uses: the-cascade-protocol/cascade-bridge-spec/.github/actions/pick@main
  with:
    repository: the-cascade-protocol/cascade-vocabulary
    checkout: cascade-vocabulary
```

A caller depends on the action's path, its inputs `repository`, `checkout` or `package`, `token` and
`python-version`, and its outputs `path`, `commit` and `how`.

## The actions and the tooling

A repository's CI calls [`scripts/compatibility.py`](scripts/compatibility.py) only through
`.github/actions/start@main`, and [`scripts/pick.py`](scripts/pick.py) through `.github/actions/pick@main`. Each
script's docstring is its usage.

`start` takes `check` (`compatibility`, the default, or `ready-to-merge`), `path`, `checkout-only`, `token` and
`python-version`, and gives one output, `report`: the path of the EARL report, when the run wrote exactly one. The
run's table is `table.md`, two folders above the report. A job that needs only the repositories a `Depends-On:` line
picks passes `checkout-only: 'true'`. Either way the action merges the pull requests named in the repository under
test into its checkout, so a step that reads the checkout comes after it.

`ready.yml`, the merge gate every repository runs:

```yaml
name: ready-to-merge

on:
  pull_request:
    types: [opened, synchronize, reopened, edited]

jobs:
  ready-to-merge:
    name: ready-to-merge
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
    concurrency:
      group: ready-${{ github.ref }}
      cancel-in-progress: true
    steps:
      - uses: the-cascade-protocol/cascade-bridge-spec/.github/actions/start@main
        with:
          check: ready-to-merge

  rerun-when-edited:
    if: github.event.action == 'edited'
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions:
      actions: write
      pull-requests: read
    steps:
      - uses: the-cascade-protocol/cascade-bridge-spec/.github/actions/rerun-when-edited@main
        with:
          workflows: check.yml
```

Make `ready-to-merge` a required status check, and keep the name: a renamed job leaves every merge waiting on a check
that never reports. An edit to a description starts only `ready.yml`; where a `Depends-On:` line or the base changed,
`rerun-when-edited` re-runs the latest run of each workflow it names on the pull request's head. On a pull request
from a fork the token is read-only, and the run says so rather than failing.

## Where this departs from Zuul

The model is OpenStack's [Zuul](https://zuul-ci.org/docs/zuul/latest/gating.html). GitHub Actions cannot reproduce
these, so a person or an agent does it by hand:

- **A named pull request changing retests nothing.** Rerun the dependent pull request's workflow: `gh run rerun`.
- **There is no gate queue**, so a pass is as fresh as its last run. Rerun the checks before merging.
- **A person merges a cycle's pull requests one after another**, and a default branch is red between the first merge
  and the last.
- **A runtime does not wait for an adapter's publish in progress.** Rerun the runtime's pull request once the
  adapter's publish run has made `build-<head>`.
- **A re-run keeps the run's commit.** After a retarget, push or run `gh pr update-branch` for a fresh merge.
- **A red `rerun-when-edited` does not block a merge.** Run the command the failed job names, and merge only once the
  re-run has passed.
- **A change to which pull requests a run follows is tried once it has merged.** The default branch's copy follows
  them to pick the version, before that version runs anything.

These are chosen:

- **A named pull request's specification runs**, rather than being read as data: the entry point hands the run to the
  version it picked. Review a pull request here as code that will run in every repository whose pull request names
  it, holding that repository's job token. It posts nothing: `.github/actions/start`, which the caller names at
  `@main`, posts the table itself.
- **A re-run is decided by the action at the ref the caller named**, not by the version the run picks.
