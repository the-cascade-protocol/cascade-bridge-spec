# The adapter manifest

An adapter's manifest is an RO-Crate 1.2, `ro-crate-metadata.json` at the package
root. What the root entity carries is [`profile/must/adapter.ttl`](profile/must/adapter.ttl);
[`../fixtures/synthetic-adapter/ro-crate-metadata.json`](../fixtures/synthetic-adapter/ro-crate-metadata.json)
is a crate that passes, and
[`../fixtures/synthetic-json-adapter/ro-crate-metadata.json`](../fixtures/synthetic-json-adapter/ro-crate-metadata.json)
one that names a `bridge:carriedFields`.

What the shapes cannot make obvious:

- **Every `bridge:` key must also be in `@context`.** JSON-LD expands it from the
  prefix alone, so only RO-Crate 1.2's own check fails.
- **A key or type without a prefix is one of
  [`../vocab/ro-crate-1.2-read-terms.context.jsonld`](../vocab/ro-crate-1.2-read-terms.context.jsonld)**,
  or the crate's own `@context` defines it: the checks read the crate without the
  network, and refuse any other.
