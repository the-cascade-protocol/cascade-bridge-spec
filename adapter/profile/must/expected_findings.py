import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rdflib import Graph, URIRef
from rdflib.namespace import DCTERMS, RDF
from rocrate_validator.models import ValidationContext
from rocrate_validator.requirements.python import PyFunctionCheck, check, requirement

from _codes import bodies_a_finding_may_carry, no_gap_of_the_scheme
from _crate import file_name_of
from _finding_rows import RowsFileError, parse
from _findings import SHAPES, report_findings, shapes_of, unmet
from _json_source import RFC_6901, NotJson, parsed, records_of, selected_by, syntax_of
from _selectors import local_name_of, notes_named_by
from _terms import BRIDGE, MF, OA


def expected_findings_of(crate):
    for test in crate.entries:
        action = crate.graph.value(test, MF.action)
        source = None if action is None else crate.graph.value(action, BRIDGE.input)
        envelope = None if action is None else crate.graph.value(action, BRIDGE.envelope)
        for notes in notes_named_by(crate, test):
            yield test, notes, source, envelope


@dataclass(frozen=True)
class Address:
    """Where a finding or a row points: its record's address, the address inside it, and the source a finding names."""

    record: str | None
    refinement: str | None
    source: URIRef | None = None


def addresses_of(graph):
    for annotation in graph.subjects(RDF.type, OA.Annotation):
        target = graph.value(annotation, OA.hasTarget)
        if target is None:
            continue
        selector = graph.value(target, OA.hasSelector)
        refined = None if selector is None else graph.value(selector, OA.refinedBy)
        yield Address(
            None if selector is None else str(graph.value(selector, RDF.value)),
            None if refined is None else str(graph.value(refined, RDF.value)),
            graph.value(target, OA.hasSource),
        )


class Fault(str):
    """A message about a selector. lxml returns an attribute as a str, so a node is never one of these."""


def selected(node, xpath, etree, document_name):
    """The one node an XPath selects, or a Fault."""
    try:
        chosen = node.xpath(xpath)
    except etree.XPathError as error:
        return Fault(f"{xpath} is not an XPath this lint can evaluate: {error}")
    if not isinstance(chosen, list):
        return Fault(f"{xpath} selects a value, where a finding selects one node of {document_name}")
    if len(chosen) != 1:
        how_many = f"{len(chosen)} nodes" if chosen else "no node"
        return Fault(f"{xpath} selects {how_many} of {document_name}, where a finding selects exactly one")
    return chosen[0]


def inside(record, node, etree):
    element = node if etree.iselement(node) else getattr(node, "getparent", lambda: None)()
    while element is not None:
        if element is record:
            return True
        element = element.getparent()
    return False


def chosen_by(node, xpath, etree):
    """The nodes an XPath selects, or None where it is not an XPath selecting nodes."""
    try:
        chosen = node.xpath(xpath)
    except etree.XPathError:
        return None
    return chosen if isinstance(chosen, list) else None


def on_its_own(record, etree):
    """The record as a Bridge evaluates a refinement against it: a document of its own, where / reaches the record element."""
    return etree.fromstring(etree.tostring(record, with_tail=False))


def rooted_at_the_document(record, refinement, etree, records_on_their_own):
    if not chosen_by(record, refinement, etree):
        return False
    if record not in records_on_their_own:
        records_on_their_own[record] = on_its_own(record, etree)
    return chosen_by(records_on_their_own[record], refinement, etree) == []


def about_the_document(document, node):
    return node is document.getroot()


def unselected(addresses, document, document_name, source, record_name, etree):
    records_on_their_own = {}
    for address in addresses:
        named = address.source
        if named is not None and named != source:
            yield (
                f"a finding names {file_name_of(named)} as its oa:hasSource, "
                f"where the entry's bridge:input is {document_name}"
            )
            continue
        xpath = address.record
        if xpath is None:
            continue
        record = selected(document, xpath, etree, document_name)
        if isinstance(record, Fault):
            yield record
            continue
        found = local_name_of(record) if etree.iselement(record) else None
        if found is None:
            yield (
                f"{xpath} selects a node of {document_name} that is not an element, "
                "where a record's selector selects the record"
            )
            continue
        if not about_the_document(document, record) and record_name and found != record_name:
            yield (
                f"{xpath} selects {found} of {document_name}, where a finding is about the document, "
                f"selecting its document element, or about a record, selecting {record_name}, "
                "the adapter's bridge:elementNameOfEachRecord"
            )
            continue
        refinement = address.refinement
        if refinement is None:
            continue
        if rooted_at_the_document(record, refinement, etree, records_on_their_own):
            yield (
                f"{refinement} is an XPath rooted at {document_name}, "
                "where a refinement is relative to the record its selector names"
            )
            continue
        within = selected(record, refinement, etree, document_name)
        if isinstance(within, Fault):
            yield within
            continue
        if not inside(record, within, etree):
            yield (
                f"{refinement} selects a node of {document_name} outside {xpath}, "
                "where a refinement selects a node of the record its selector names"
            )


def of_the_wrong_kind(graph, json):
    """Each selector whose kind is not the one the adapter's source syntax takes."""
    for target in graph.objects(None, OA.hasTarget):
        selector = graph.value(target, OA.hasSelector)
        for chosen in (selector, None if selector is None else graph.value(selector, OA.refinedBy)):
            if chosen is None:
                continue
            pointer = (chosen, RDF.type, OA.FragmentSelector) in graph and (
                chosen,
                DCTERMS.conformsTo,
                URIRef(RFC_6901),
            ) in graph
            if json and not pointer:
                yield (
                    f"{graph.value(chosen, RDF.value)} is not written as a JSON Pointer, where a finding about a "
                    f"JSON document selects by an oa:FragmentSelector whose dcterms:conformsTo is <{RFC_6901}>"
                )
            elif not json and (chosen, RDF.type, OA.XPathSelector) not in graph:
                yield (
                    f"{graph.value(chosen, RDF.value)} is not written as an XPath, where a finding about an "
                    "XML document selects by an oa:XPathSelector"
                )


def one_of(value, pointer, document_name):
    """The one (reference tokens, node) a pointer selects, or a Fault."""
    chosen = selected_by(value, pointer)
    if len(chosen) != 1:
        how_many = f"{len(chosen)} nodes" if chosen else "no node"
        return Fault(f"{pointer!r} selects {how_many} of {document_name}, where a finding selects exactly one")
    return chosen[0]


def unselected_json(addresses, value, document_name, source, record_path):
    records = set()
    if record_path is not None:
        try:
            records = {tokens for tokens, _ in records_of(value, record_path)}
        except ValueError:
            records = set()
    for address in addresses:
        named = address.source
        if named is not None and named != source:
            yield (
                f"a finding names {file_name_of(named)} as its oa:hasSource, "
                f"where the entry's bridge:input is {document_name}"
            )
            continue
        pointer = address.record
        if pointer is None:
            continue
        record = one_of(value, pointer, document_name)
        if isinstance(record, Fault):
            yield record
            continue
        tokens, node = record
        if tokens and tokens not in records:
            yield (
                f"{pointer!r} selects a node of {document_name} that is no record, where a finding is about the "
                f"document, selecting its value by the empty pointer, or about a record, selecting a node "
                f"{record_path}, its envelope's bridge:jsonPathOfEachRecord, selects"
            )
            continue
        if address.refinement is None:
            continue
        within = one_of(node, address.refinement, f"the record {pointer!r} selects")
        if isinstance(within, Fault):
            yield within


def faulty(crate):
    entries = list(expected_findings_of(crate))
    if not entries:
        return

    try:
        from lxml import etree
    except ImportError:
        yield "lxml is not installed (pip install lxml), so no finding's selector was evaluated"
        return

    shapes = shapes_of(SHAPES)
    coded = bodies_a_finding_may_carry(crate)
    no_gap = no_gap_of_the_scheme(crate)
    record_name = str(crate.graph.value(crate.root, BRIDGE.elementNameOfEachRecord) or "")
    json = syntax_of(crate) == "json"
    for test, notes, source, envelope in entries:
        name = crate.name_of(test)
        path = crate.file_at(notes.iri)
        if path is None:
            yield f"{name}: {notes.named_by} names {notes.iri}, which is not a file in this package"
            continue
        if notes.rows:
            try:
                rows = parse(path.read_text(encoding="utf-8"))
            except (RowsFileError, UnicodeDecodeError) as error:
                yield f"{name}: {path.name}: {error}"
                continue
            bodies = {URIRef(row.body) for row in rows}
            addresses = [Address(row.record, row.at) for row in rows]
        else:
            graph = Graph()
            try:
                graph.parse(path, format="turtle", publicID=str(notes.iri))
            except Exception as error:
                yield f"{name}: {path.name} does not parse as Turtle\n{error}"
                continue
            if not len(graph):
                continue
            if (None, RDF.type, OA.Annotation) not in graph:
                yield (
                    f"{name}: {path.name} holds statements and carries no oa:Annotation, where an entry's "
                    "bridge:expectedFindings is every finding its input produces, each one an oa:Annotation, "
                    "and is empty where it produces none"
                )
                continue
            for message in unmet(graph, shapes):
                yield f"{name}: {path.name}: {message}"
            bodies = set(graph.objects(None, OA.hasBody))
            addresses = list(addresses_of(graph))
        for body in sorted(bodies):
            if isinstance(body, URIRef) and body not in coded:
                yield f"{name}: {path.name}: {body} {no_gap}"
        if not notes.rows:
            for message in sorted(set(of_the_wrong_kind(graph, json))):
                yield f"{name}: {path.name}: {message}"
        input_path = None if source is None else crate.file_at(source)
        if input_path is None:
            continue
        if json:
            try:
                value = parsed(input_path.read_bytes())
            except NotJson:
                continue
            record_path = None if envelope is None else crate.graph.value(envelope, BRIDGE.jsonPathOfEachRecord)
            for message in unselected_json(
                addresses, value, input_path.name, source, None if record_path is None else str(record_path)
            ):
                yield f"{name}: {path.name}: {message}"
            continue
        try:
            document = etree.parse(str(input_path))
        except etree.Error:
            continue
        for message in unselected(addresses, document, input_path.name, source, record_name, etree):
            yield f"{name}: {path.name}: {message}"


@requirement(name="Expected findings")
class ExpectedFindings(PyFunctionCheck):
    """Every findings file a test names is a Turtle graph of Web Annotations or a file of rows, each selecting one node of the entry's input."""

    @check(name="every expected finding selects the node it is about")
    def run_check(self, context: ValidationContext) -> bool:
        return report_findings(self, context, faulty)
