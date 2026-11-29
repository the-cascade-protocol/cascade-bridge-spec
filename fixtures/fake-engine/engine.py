#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

EARL = """@prefix earl: <http://www.w3.org/ns/earl#> .

<https://example.org/fake-engine> a earl:Software .
"""

ASSERTION = """
[] a earl:Assertion ;
  earl:assertedBy <https://example.org/fake-engine> ;
  earl:subject <https://example.org/fake-engine> ;
  earl:test <{manifest}#{test}> ;
  earl:mode earl:automatic ;
  earl:result [ a earl:TestResult ; earl:outcome earl:{outcome} ] .
"""

CANNED = {
    "passed": {
        "example-0001": "passed",
        "example-0002": "cantTell",
        "example-0003": "passed",
        "example-0004": "passed",
        "example-0005": "passed",
        "example-0006": "passed",
        "example-0008": "passed",
        "example-0002-and-example-0007-name-one-record": "passed",
        "example-0008-names-two-records": "passed",
        "example-0001-with-its-notes-as-rows": "passed",
        "example-0003-with-its-notes-as-rows": "passed",
        "example-0004-with-its-notes-as-rows": "passed",
        "example-0005-with-its-notes-as-rows": "passed",
        "example-0001-with-no-notes-file": "passed",
        "example-release-2026-01": "untested",
    },
    "failed": {
        "example-0001": "failed",
        "example-0002": "cantTell",
        "example-0003": "passed",
        "example-0004": "passed",
        "example-0005": "passed",
        "example-0006": "passed",
        "example-0008": "passed",
        "example-0002-and-example-0007-name-one-record": "passed",
        "example-0008-names-two-records": "passed",
        "example-0001-with-its-notes-as-rows": "passed",
        "example-0003-with-its-notes-as-rows": "passed",
        "example-0004-with-its-notes-as-rows": "passed",
        "example-0005-with-its-notes-as-rows": "passed",
        "example-0001-with-no-notes-file": "passed",
        "example-release-2026-01": "untested",
    },
    "partial": {"example-0001": "passed"},
}

GRAPH = {
    "turtle": """@prefix ex: <https://example.org/fake-engine/> .

<https://example.org/fake-engine/record/1> a ex:Record .
""",
    "ntriples": (
        "<https://example.org/fake-engine/record/1>"
        " <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
        " <https://example.org/fake-engine/Record> .\n"
    ),
}

FINDINGS = {
    "turtle": """@prefix oa: <http://www.w3.org/ns/oa#> .

<https://example.org/fake-engine/finding/1> a oa:Annotation ;
  oa:hasTarget <https://example.org/fake-engine/record/1> .
""",
    "ntriples": (
        "<https://example.org/fake-engine/finding/1>"
        " <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
        " <http://www.w3.org/ns/oa#Annotation> .\n"
        "<https://example.org/fake-engine/finding/1>"
        " <http://www.w3.org/ns/oa#hasTarget>"
        " <https://example.org/fake-engine/record/1> .\n"
    ),
}


def test(args, adapter):
    print(f"fake engine: testing {adapter}, report canned {args.canned}")
    if args.vocabularies is not None:
        print(f"fake engine: vocabularies {args.vocabularies}")
    if args.earl is None or args.canned == "none":
        return 0
    if args.canned == "garbled":
        args.earl.write_text("this is not Turtle {\n", encoding="utf-8")
        return 0
    if args.canned in ("listed", "everything-passed"):
        args.earl.write_text(EARL + as_the_manifest_lists(adapter, args.canned == "listed"), encoding="utf-8")
        return 0
    manifest = (adapter / "fixtures" / "manifest.ttl").as_uri()
    body = EARL + "".join(
        ASSERTION.format(manifest=manifest, test=name, outcome=outcome) for name, outcome in CANNED[args.canned].items()
    )
    args.earl.write_text(body, encoding="utf-8")
    return 0


def as_the_manifest_lists(adapter, honour_the_outcomes):
    """An assertion for each entry: failed by the check it lists, or passed, whatever it lists."""
    import rdflib

    path = adapter / "fixtures" / "manifest.ttl"
    manifest = turtle(path.read_bytes(), path.as_uri())
    listing = next(manifest.subjects(rdflib.URIRef(MF + "entries"), None))
    assertions = ""
    for entry in manifest.items(manifest.value(listing, rdflib.URIRef(MF + "entries"))):
        check = manifest.value(entry, rdflib.URIRef(BRIDGE + "expectedFailedCheck"))
        outcome = "failed" if honour_the_outcomes and check else "passed"
        by = f" ; <{BRIDGE}failedCheck> <{check}>" if honour_the_outcomes and check else ""
        assertions += (
            f"\n[] a earl:Assertion ; earl:test <{entry}> ;\n"
            f"  earl:result [ a earl:TestResult ; earl:outcome earl:{outcome}{by} ] .\n"
        )
    return assertions


def names_a_vocabulary_file(adapter):
    crate = json.loads((adapter / "ro-crate-metadata.json").read_text(encoding="utf-8"))
    return any("bridge:vocabularyFile" in entity for entity in crate["@graph"])


def convert(args, adapter):
    if args.document is None or not args.document.is_file():
        print(f"fake engine: {args.document} is not a document to convert", file=sys.stderr)
        return 2
    if args.findings is not None and args.vocabularies is None and names_a_vocabulary_file(adapter):
        print(f"fake engine: {adapter} names a bridge:vocabularyFile and no --vocabularies was given", file=sys.stderr)
        return 2
    print(f"fake engine: converting {args.document} with {adapter}; detect answered true", file=sys.stderr)
    graph = GRAPH[args.format]
    if args.out is None:
        sys.stdout.write(graph)
    else:
        args.out.write_text(graph, encoding="utf-8")
    if args.findings is not None:
        args.findings.write_text(FINDINGS[args.format], encoding="utf-8")
    return 0


CRATE = "ro-crate-metadata.json"
BRIDGE = "https://ns.cascadeprotocol.org/bridge/v1-draft#"
SCHEMA = "http://schema.org/"
CASCADE = "https://ns.cascadeprotocol.org/cascade#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
OA = "http://www.w3.org/ns/oa#"
OA_HAS_SOURCE = OA + "hasSource"
FORMATS = {"turtle": "turtle", "ntriples": "nt"}
MF = "http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#"
ASSERTION_OF = """
[] a earl:Assertion ;
  earl:assertedBy <https://example.org/fake-engine> ;
  earl:subject <https://example.org/fake-engine> ;
  earl:test <{entry}> ;
  earl:mode earl:automatic ;
  earl:result [ a earl:TestResult ; earl:outcome earl:{outcome}{failed_by} ] .
"""
OUTCOMES = {"InputOnlyTest": "cantTell", "DatasetCompletionTest": "untested"}

LIBRARY = {
    "holds": {},
    "test-reports-every-entry-passed": {},
    "document-kind-for-adapter": {"adapterFailure": "documentFailure"},
    "file-iri-in-findings": {},
    "none": {},
}


class Failure(Exception):
    def __init__(self, kind, map=None, path=None):
        super().__init__(kind)
        self.kind, self.map, self.path = kind, map, path

    def result(self, mode):
        failure = {"kind": LIBRARY[mode].get(self.kind, self.kind)}
        if self.map is not None:
            failure.update(map=self.map, path=self.path)
        return {"failure": failure}


def listed(value):
    return value if isinstance(value, list) else [] if value is None else [value]


def crate_of(metadata):
    crate = json.loads(metadata)
    nodes = {node.get("@id"): node for node in crate["@graph"]}
    return crate, nodes, nodes["./"]


def described(adapter_iri, metadata):
    """The description's triples: the crate's own terms, and the files a load and a test need."""
    crate, nodes, root = crate_of(metadata)
    at = adapter_iri + CRATE

    def inside(value):
        if isinstance(value, dict) and isinstance(value.get("@id"), str):
            resolved = urljoin(at, value["@id"])
            if resolved.startswith(adapter_iri):
                return resolved.removeprefix(adapter_iri).split("#")[0]
        return None

    envelopes = listed(root.get("bridge:envelope"))
    load = [CRATE]
    for node in [root, *(nodes.get(envelope["@id"], {}) for envelope in envelopes)]:
        for key, value in node.items():
            if key.startswith("bridge:") and key != "bridge:testManifest":
                load += [path for path in map(inside, listed(value)) if path]
    files = [CRATE, *(inside(node) for node in crate["@graph"] if "File" in listed(node.get("@type")))]
    iri, literal = "iri", "literal"
    return [
        (RDF_TYPE, iri, BRIDGE + "Adapter"),
        *((SCHEMA + "identifier", literal, value) for value in listed(root.get("identifier"))),
        *((SCHEMA + "version", literal, value) for value in listed(root.get("version"))),
        *((BRIDGE + "sourceMediaType", literal, value) for value in listed(root.get("bridge:sourceMediaType"))),
        *((BRIDGE + "envelope", iri, urljoin(at, envelope["@id"])) for envelope in envelopes),
        *(
            (BRIDGE + "cascadeVocabularyRepository", iri, urljoin(at, repository["@id"]))
            for repository in listed(root.get("bridge:cascadeVocabularyRepository"))
        ),
        *((BRIDGE + "vocabularyFile", literal, path) for path in listed(root.get("bridge:vocabularyFile"))),
        *((BRIDGE + "loadFile", literal, path) for path in dict.fromkeys(load)),
        *((BRIDGE + "crateFile", literal, path) for path in dict.fromkeys(path for path in files if path)),
    ]


def n_triples(subject, triples):
    """N-Triples, which is Turtle too."""
    return "".join(
        f"<{subject}> <{predicate}> " + (f"<{value}>" if kind == "iri" else json.dumps(value)) + " .\n"
        for predicate, kind, value in triples
    )


def library_files(given):
    """A map's bytes by key, where the calls file gave one."""
    return None if given is None else {key: Path(path).read_bytes() for key, path in given["files"].items()}


def needed(adapter, vocabulary, iri, wanted):
    if CRATE not in adapter:
        raise Failure("fileMissingFailure", "adapter", CRATE)
    triples = described(iri, adapter[CRATE])
    for path in (value for predicate, _, value in triples if predicate == BRIDGE + wanted):
        if path not in adapter:
            raise Failure("fileMissingFailure", "adapter", path)
    vocabulary_files = [value for predicate, _, value in triples if predicate == BRIDGE + "vocabularyFile"]
    for path in vocabulary_files if vocabulary is not None else []:
        if path not in vocabulary:
            raise Failure("fileMissingFailure", "vocabulary", path)
    return triples, vocabulary_files


def parsed(kind, data, parse):
    try:
        return parse(data)
    except Exception as error:
        raise Failure(kind) from error


def turtle(data, base):
    import rdflib

    return rdflib.Graph().parse(data=data, format="turtle", publicID=base)


def load_adapter(given):
    from rdflib.plugins.sparql.parser import parseQuery

    iri = given["adapter"]["iri"]
    adapter, vocabulary = library_files(given["adapter"]), library_files(given.get("vocabulary"))
    triples, vocabulary_files = needed(adapter, vocabulary, iri, "loadFile")
    for path in (value for predicate, _, value in triples if predicate == BRIDGE + "loadFile"):
        if path.endswith(".rq"):
            parsed("adapterFailure", adapter[path], lambda data: parseQuery(data.decode("utf-8")))
        elif path.endswith(".ttl"):
            parsed("adapterFailure", adapter[path], lambda data, path=path: turtle(data, iri + path))
    for path in vocabulary_files if vocabulary is not None else []:
        parsed(
            "vocabularyFailure",
            vocabulary[path],
            lambda data, path=path: turtle(data, given["vocabulary"]["iri"] + path),
        )
    _, nodes, root = crate_of(adapter[CRATE])
    envelopes = {urljoin(iri + CRATE, envelope["@id"]): nodes[envelope["@id"]] for envelope in root["bridge:envelope"]}
    return {"iri": iri, "root": root, "envelopes": envelopes, "vocabulary": vocabulary is not None}


def json_text(data):
    """A JSON object or array written in UTF-8 with no byte order mark, NaN or lone surrogate: all the lift reads."""

    def no_constant(name):
        raise ValueError(name)

    value = json.loads(data.decode("utf-8"), parse_constant=no_constant)
    json.dumps(value, ensure_ascii=False).encode("utf-8")
    if not isinstance(value, (dict, list)):
        raise ValueError("not an object or an array")
    return value


def read_document(loaded, document):
    data = Path(document["path"]).read_bytes()
    envelope = document.get("envelope")
    if envelope is not None and envelope not in loaded["envelopes"]:
        raise Failure("documentFailure")
    if loaded["root"]["bridge:sourceMediaType"].endswith("json"):
        return parsed("documentFailure", data, json_text)
    return parsed("documentFailure", data, ElementTree.fromstring)


def local_name(element):
    return element.tag.rsplit("}", 1)[-1]


def ask(given, loaded, _):
    document = read_document(loaded, given["document"])
    names = {envelope.get("bridge:docRootElementName") for envelope in loaded["envelopes"].values()}
    if isinstance(document, dict):
        members = {envelope.get("bridge:docRootMemberName") for envelope in loaded["envelopes"].values()}
        return {"answer": any(member in document for member in members)}
    record = loaded["root"].get("bridge:elementNameOfEachRecord")
    holds_a_record = local_name(document) == record or any(local_name(child) == record for child in document)
    return {"answer": local_name(document) in names and holds_a_record}


def committed(document, kind):
    """The adapter's own expected file for a document it committed under fixtures/in/, and the IRI it is read at."""
    path, iri = Path(document["path"]), document["iri"]
    file = path.parent.parent / kind / f"{path.stem}.ttl"
    if path.parent.name != "in" or "/in/" not in iri or not file.is_file():
        raise Failure("bridgeFailure")
    return file.read_bytes(), f"{iri.rsplit('/in/', 1)[0]}/{kind}/{path.stem}.ttl"


def convert_document(given, loaded, mode):
    import rdflib

    document = given["document"]
    read_document(loaded, document)
    facts = document.get("facts")
    if facts is not None:
        supplied = parsed("factsFailure", Path(facts["path"]).read_bytes(), lambda data: turtle(data, facts["iri"]))
        for base in supplied.objects(None, rdflib.URIRef(CASCADE + "serverBaseUrl")):
            if urlsplit(str(base)).username is not None:
                raise Failure("factsFailure")
    written = {"graph": turtle(*committed(document, "expected"))}
    if loaded["vocabulary"] and (given.get("findings") or given.get("census")):
        findings = asked_for(turtle(*committed(document, "findings")), given)
        if mode == "file-iri-in-findings":
            for target in list(findings.subjects(rdflib.URIRef(OA_HAS_SOURCE), None)):
                findings.set((target, rdflib.URIRef(OA_HAS_SOURCE), rdflib.URIRef(Path(document["path"]).as_uri())))
        written["findings"] = findings
    return {name: graph.serialize(format=FORMATS[given["format"]]) for name, graph in written.items()}


def asked_for(findings, given):
    """The committed findings, less the census or every other finding where the call does not ask for it."""
    import rdflib

    census = rdflib.URIRef(CASCADE + "SourcePathNotAccounted")
    for annotation in list(findings.subjects(rdflib.RDF.type, rdflib.URIRef(OA + "Annotation"))):
        if given.get("census" if (annotation, rdflib.URIRef(OA + "hasBody"), census) in findings else "findings"):
            continue
        nodes = [annotation]
        while nodes:
            node = nodes.pop()
            for _, _, held in list(findings.triples((node, None, None))):
                if isinstance(held, rdflib.BNode):
                    nodes.append(held)
            findings.remove((node, None, None))
    return findings


def files_a_manifest_names(manifest, iri):
    import rdflib

    for term in ("input", "facts", "expectedGraph", "expectedFindings", "expectedFindingRows"):
        for named in manifest.objects(None, rdflib.URIRef(BRIDGE + term)):
            if str(named).startswith(iri):
                yield str(named)[len(iri) :]


def test_adapter(given, mode):
    import rdflib

    iri = given["adapter"]["iri"]
    adapter, vocabulary = library_files(given["adapter"]), library_files(given.get("vocabulary"))
    if vocabulary is None and CRATE in adapter and "bridge:vocabularyFile" in crate_of(adapter[CRATE])[2]:
        raise Failure("vocabularyFailure")
    needed(adapter, vocabulary, iri, "crateFile")
    named = crate_of(adapter[CRATE])[2]["bridge:testManifest"]["@id"]
    manifest = turtle(adapter[named], iri + named)
    for path in sorted(set(files_a_manifest_names(manifest, iri))):
        if path not in adapter:
            raise Failure("fileMissingFailure", "adapter", path)
    listing = next(manifest.subjects(rdflib.URIRef(BRIDGE + "adapter"), None))
    entries = manifest.items(manifest.value(listing, rdflib.URIRef(MF + "entries")))
    report = EARL
    for entry in entries:
        check = manifest.value(entry, rdflib.URIRef(BRIDGE + "expectedFailedCheck"))
        fails = check is not None and mode != "test-reports-every-entry-passed"
        report += ASSERTION_OF.format(
            entry=entry,
            outcome="failed"
            if fails
            else OUTCOMES.get(str(manifest.value(entry, rdflib.RDF.type)).removeprefix(BRIDGE), "passed"),
            failed_by=f" ; <{BRIDGE}failedCheck> <{check}>" if fails else "",
        )
    return report


def run_library(args):
    calls = json.loads(args.calls.read_text(encoding="utf-8"))
    if args.library == "none":
        print("fake engine: library results canned none, so none written")
        return 0
    for case in calls["cases"]:
        written = args.results / case["name"]
        written.mkdir(parents=True, exist_ok=True)
        loaded = None
        for position, call in enumerate(case["calls"], 1):
            [(operation, given)] = call.items()
            if operation in ("ask", "convert") and loaded is None:
                continue
            try:
                result = {}
                if operation == "describe":
                    metadata = Path(given["metadata"]).read_bytes()
                    graph = n_triples(given["adapter"], described(given["adapter"], metadata))
                    (written / f"{position}.graph").write_text(graph, encoding="utf-8")
                elif operation == "load":
                    loaded = load_adapter(given)
                elif operation == "ask":
                    result = ask(given, loaded, args.library)
                elif operation == "convert":
                    result = {"detected": ask(given, loaded, args.library)["answer"]}
                    for name, data in convert_document(given, loaded, args.library).items():
                        (written / f"{position}.{name}").write_text(data, encoding="utf-8")
                else:
                    (written / f"{position}.report").write_text(test_adapter(given, args.library), encoding="utf-8")
            except Failure as failure:
                result = failure.result(args.library)
            (written / f"{position}.json").write_text(json.dumps(result), encoding="utf-8")
    print(f"fake engine: {len(calls['cases'])} library cases, results canned {args.library}")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--canned",
        choices=("passed", "failed", "partial", "none", "garbled", "listed", "everything-passed"),
        default="passed",
    )
    parser.add_argument("--library", choices=tuple(LIBRARY), default="holds")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("test", "convert"):
        command = commands.add_parser(name)
        command.add_argument("adapter", type=Path)
        command.add_argument("document", type=Path, nargs="?")
        command.add_argument("--earl", type=Path)
        command.add_argument("--vocabularies", type=Path)
        command.add_argument("--datasets", action="store_true")
        command.add_argument("--out", type=Path)
        command.add_argument("--findings", type=Path)
        command.add_argument("--format", choices=tuple(GRAPH), default="turtle")
    library = commands.add_parser("library")
    library.add_argument("calls", type=Path)
    library.add_argument("results", type=Path)
    args = parser.parse_args()

    if args.command == "library":
        return run_library(args)
    adapter = args.adapter.resolve()
    if not (adapter / "ro-crate-metadata.json").is_file():
        print(f"fake engine: {adapter} holds no ro-crate-metadata.json", file=sys.stderr)
        return 2
    return {"test": test, "convert": convert}[args.command](args, adapter)


if __name__ == "__main__":
    sys.exit(main())
