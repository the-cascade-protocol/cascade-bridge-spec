# vocab — Agent Context

- **A test type's `rdfs:comment` is its comparison rule**, because a Bridge
  implements it and nothing here can run it. The rule, not the reasons for it.
- `ro-crate-1.2-read-terms.context.jsonld` gives each RO-Crate 1.2 term a crate
  uses the IRI the published context gives it, and no term that context does
  not give. A term is added with its published entry in
  `tests/adapter_profile/published_context_entries.json`, and the statements of
  the synthetic adapter's crate, as the published context gives them, are saved
  in `tests/adapter_profile/crate_graphs/`.
