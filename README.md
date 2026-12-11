# cascade-bridge-spec

What is the same for every Cascade adapter and every runtime that loads one, and the checks that test them together.

**DRAFT: no compatibility is promised before a numbered v1.** Every namespace is `v1-draft`.

An adapter turns documents of one source format into Cascade records. It is tables and rules, built with the converter
[cascade-bridge-rs](https://github.com/the-cascade-protocol/cascade-bridge-rs) into one WebAssembly module that a
runtime loads, and one command-line program.

[The Cascade hub](https://reference.cascadeprotocol.org/) says where to go for each thing, and lists every repository.

| to find out | look at |
|---|---|
| what an adapter is, its module, its command-line program, its tables, its findings and what it publishes | [`adapter/`](adapter/) |
| how repositories are tested together, and how paired pull requests land | [`compatibility.md`](compatibility.md) |
| the terms facts, findings and `compatibility.json` are written in | [`vocab/bridge.ttl`](vocab/bridge.ttl) |
| the format of a benchmark result file | [`bench/result.schema.json`](bench/result.schema.json) |
| the converter, its shared rules, and the scripts and workflow steps every adapter is built with | [cascade-bridge-rs](https://github.com/the-cascade-protocol/cascade-bridge-rs) |
| the adapters | [FHIR R4](https://github.com/the-cascade-protocol/cascade-bridge-adapter-fhir-r4), [C-CDA](https://github.com/the-cascade-protocol/cascade-bridge-adapter-ccda) |
| each adapter's crosswalk | [reference.cascadeprotocol.org/adapters](https://reference.cascadeprotocol.org/adapters/) |

Apache-2.0.
