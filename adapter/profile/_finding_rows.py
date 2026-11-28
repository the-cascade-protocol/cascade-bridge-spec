import json
import re
from dataclasses import dataclass

from rdflib import Literal, URIRef
from rdflib.namespace import XSD

COLUMNS = ("?body", "?record", "?at", "?value")
COUNT_COLUMN = "?count"
SIMPLE_ESCAPES = {"\\": "\\", '"': '"', "'": "'", "t": "\t", "n": "\n", "r": "\r", "b": "\b", "f": "\f"}
HEX = re.compile(r"[0-9a-fA-F]+")
LANGUAGE = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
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


def bracketed(cell):
    """The IRI between angle brackets, or None where the cell is not one."""
    if not (cell.startswith("<") and cell.endswith(">")) or len(cell) < 3:
        return None
    iri = cell[1:-1]
    return None if any(character in iri for character in '<>" \t') else iri


def value_of(cell):
    if cell.startswith("<"):
        iri = bracketed(cell)
        if iri is None:
            raise ValueError(f"{shown(cell)} is not an IRI in angle brackets")
        return URIRef(iri)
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
        datatype = bracketed(after[2:])
        if datatype is None:
            raise ValueError(f"{shown(cell)} holds {shown(after)} after its string, where a datatype is ^^<iri>")
        return Literal(text) if datatype == str(XSD.string) else Literal(text, datatype=URIRef(datatype))
    if after.startswith("@") and LANGUAGE.fullmatch(after[1:]):
        return Literal(text, lang=after[1:].lower())
    raise ValueError(
        f'{shown(cell)} holds a quote that is not written \\", or {shown(after)} after its closing quote, '
        "where only ^^<datatype> or @language may follow"
    )


def count_of(cell):
    if not cell:
        return None
    if not DIGITS.fullmatch(cell) or int(cell) == 0:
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
    """The rows a file holds, or a RowsFileError naming the line that cannot be read."""
    return parse(path.read_text(encoding="utf-8"))
