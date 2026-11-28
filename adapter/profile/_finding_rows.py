import json
import re
from dataclasses import dataclass

from rdflib import Literal, URIRef
from rdflib.namespace import XSD

COLUMNS = ("?body", "?record", "?at", "?value")
COUNT_COLUMN = "?count"
SIMPLE_ESCAPES = {"\\": "\\", '"': '"', "'": "'", "t": "\t", "n": "\n", "r": "\r", "b": "\b", "f": "\f"}
HEX = re.compile(r"[0-9a-fA-F]+")
ALPHA, DIGIT, ALNUM = "[A-Za-z]", "[0-9]", "[A-Za-z0-9]"
LANGUAGE = re.compile(
    # RFC 5646 section 2.1 "langtag", "privateuse" alone, and the irregular grandfathered tags: what oxilangtag, which
    # oxrdf checks a Bridge's language-tagged literal against, takes as well-formed.
    rf"(?:{ALPHA}{{2,3}}(?:-{ALPHA}{{3}}){{0,3}}|{ALPHA}{{4}}|{ALPHA}{{5,8}})"
    rf"(?:-{ALPHA}{{4}})?(?:-(?:{ALPHA}{{2}}|{DIGIT}{{3}}))?"
    rf"(?:-(?:{ALNUM}{{5,8}}|{DIGIT}{ALNUM}{{3}}))*"
    rf"(?:-[0-9A-WY-Za-wy-z](?:-{ALNUM}{{2,8}})+)*(?:-x(?:-{ALNUM}{{1,8}})+)?"
    rf"|x(?:-{ALNUM}{{1,8}})+"
    r"|en-GB-oed|i-(?:ami|bnn|default|enochian|hak|klingon|lux|mingo|navajo|pwn|tao|tay|tsu)|sgn-(?:BE-FR|BE-NL|CH-DE)",
    re.IGNORECASE,
)
SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
NOT_IN_AN_IRI = frozenset('<>"{}|^`\\')
LARGEST_COUNT = 2**64 - 1
DIGITS = re.compile(r"[0-9]+")


class RowsFileError(ValueError):
    """The line a rows file cannot be read at, and why, as a Bridge says it."""


@dataclass(frozen=True)
class Row:
    body: str
    record: str
    at: str | None
    value: Literal | URIRef | None
    count: int | None


def shown(text):
    return json.dumps(text, ensure_ascii=False)


def unescaped(cell):
    if len(cell) < 2 or not (cell.startswith('"') and cell.endswith('"')):
        raise ValueError(f"{shown(cell)} is not a quoted string")
    characters = iter(cell[1:-1])
    text = []
    for character in characters:
        if character == '"':
            raise ValueError(f'{shown(cell)} holds a quote that is not written \\"')
        if character != "\\":
            text.append(character)
            continue
        escape = next(characters, None)
        if escape is None:
            raise ValueError(f"{shown(cell)} ends in a lone backslash")
        if escape in SIMPLE_ESCAPES:
            text.append(SIMPLE_ESCAPES[escape])
        elif escape in "uU":
            length = 4 if escape == "u" else 8
            digits = "".join(next(characters, "") for _ in range(length))
            if len(digits) != length or not HEX.fullmatch(digits) or not 0 <= int(digits, 16) < 0x110000:
                raise ValueError(f"{shown(cell)} holds \\{escape}{digits}, no character")
            if 0xD800 <= int(digits, 16) < 0xE000:
                raise ValueError(f"{shown(cell)} holds \\{escape}{digits}, no character")
            text.append(chr(int(digits, 16)))
        else:
            raise ValueError(f"{shown(cell)} holds the escape \\{escape}")
    return "".join(text)


def is_absolute(iri):
    """An IRI with a scheme and none of the characters a Bridge's IRI parser refuses, as oxiri takes one."""
    return bool(SCHEME.match(iri)) and not any(c in NOT_IN_AN_IRI or c <= " " for c in iri)


def absolute(cell):
    """The IRI between angle brackets, which must be an absolute one."""
    iri = bracketed(cell)
    if iri is None:
        raise ValueError(f"{shown(cell)} is not an IRI in angle brackets")
    if not is_absolute(iri):
        raise ValueError(f"{shown(cell)} is not an absolute IRI")
    return iri


def bracketed(cell):
    """The IRI between angle brackets, or None where the cell is not one."""
    if not (cell.startswith("<") and cell.endswith(">")) or len(cell) < 3:
        return None
    iri = cell[1:-1]
    return None if any(character in iri for character in '<>" \t') else iri


def value_of(cell):
    if cell.startswith("<"):
        return URIRef(absolute(cell))
    if not cell.startswith('"'):
        raise ValueError(
            f"{shown(cell)} is not a quoted string, an IRI in angle brackets, "
            "or a quoted string followed by ^^<datatype> or @language"
        )
    closing, at = None, 1
    while at < len(cell):
        if cell[at] == "\\":
            at += 2
            continue
        if cell[at] == '"':
            closing = at
            break
        at += 1
    if closing is None:
        raise ValueError(f"{shown(cell)} has no closing quote")
    text, after = unescaped(cell[: closing + 1]), cell[closing + 1 :]
    if not after:
        return Literal(text)
    if after.startswith("^^"):
        if bracketed(after[2:]) is None:
            raise ValueError(f"{shown(cell)} holds {shown(after)} after its string, where a datatype is ^^<iri>")
        datatype = absolute(after[2:])
        return Literal(text) if datatype == str(XSD.string) else Literal(text, datatype=URIRef(datatype))
    if after.startswith("@"):
        if not LANGUAGE.fullmatch(after[1:]):
            raise ValueError(f"{shown(cell)} holds {shown(after[1:])}, which is not a well-formed language tag")
        return Literal(text, lang=after[1:].lower())
    raise ValueError(
        f'{shown(cell)} holds a quote that is not written \\", or {shown(after)} after its closing quote, '
        "where only ^^<datatype> or @language may follow"
    )


def count_of(cell):
    if not cell:
        return None
    if not DIGITS.fullmatch(cell) or not 0 < int(cell) <= LARGEST_COUNT:
        raise ValueError(f"{shown(cell)} is no count")
    return None if int(cell) == 1 else int(cell)


def row_of(cells):
    body = bracketed(cells[0])
    if body is None:
        raise ValueError(f"{shown(cells[0])} is not an IRI in angle brackets")
    return Row(
        body,
        unescaped(cells[1]),
        unescaped(cells[2]) if cells[2] else None,
        value_of(cells[3]) if cells[3] else None,
        count_of(cells[4]) if len(cells) > 4 else None,
    )


def parse(text):
    """The rows a file holds, in the order it writes them, or a RowsFileError naming the line that cannot be read."""
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    header = "\t".join(COLUMNS)
    first = lines[0]
    with_count = first == f"{header}\t{COUNT_COLUMN}"
    if not with_count and first != header:
        raise RowsFileError(
            f"line 1 is {shown(first)}, where the header is {shown(header)}, "
            f"with {shown(COUNT_COLUMN)} after it where a row says a count"
        )
    width = len(COLUMNS) + with_count
    numbered = list(enumerate(lines[1:], start=2))
    if numbered and not numbered[-1][1]:
        numbered.pop()
    rows = []
    for number, line in numbered:
        cells = line.split("\t")
        if len(cells) != width:
            raise RowsFileError(
                f"line {number} has {len(cells)} cell(s) separated by tabs, where the header has {width}"
            )
        try:
            rows.append(row_of(cells))
        except ValueError as error:
            raise RowsFileError(f"line {number}: {error}") from error
    return rows


def parse_file(path):
    """The rows a file holds, read as bytes and decoded as UTF-8 as a Bridge reads it: a carriage return not before a
    line feed is text, not a line end."""
    return parse(path.read_bytes().decode("utf-8"))
