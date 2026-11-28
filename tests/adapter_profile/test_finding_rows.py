import json
from pathlib import Path

import pytest
from rdflib import Literal, URIRef
from rdflib.namespace import XSD

from _finding_rows import Row, RowsFileError, parse, parse_file
from _selectors import rows_in

BODY = "https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note"
HEADER = "?body\t?record\t?at\t?value"
WITH_A_COUNT = HEADER + "\t?count"


TABLE = Path(__file__).resolve().parents[2] / "fixtures" / "finding-rows"
VERDICTS = json.loads((TABLE / "verdicts.json").read_text(encoding="utf-8"))


def written_as_in_the_table(value):
    if value is None:
        return None
    if isinstance(value, URIRef):
        return {"iri": str(value)}
    if value.language:
        return {"language": [str(value), value.language]}
    if value.datatype:
        return {"typed": [str(value), str(value.datatype)]}
    return {"plain": str(value)}


def one_row(*cells, header=HEADER):
    return f"{header}\n<{BODY}>\t" + "\t".join(cells) + "\n"


def refused(text):
    with pytest.raises(RowsFileError) as raised:
        parse(text)
    return str(raised.value)


class TestReadingAFileOfRows:
    """Reading a file of rows · adapter/profile/_finding_rows.py

    A rows file is tab-separated: a header, then one line for each finding the conversion of a test's input writes,
    saying the body, the record's address, the address inside it, the value and, where it is not one, the count.
    """

    class TestGivenAHeader:
        def test_reads_a_file_of_no_rows_from_its_header_alone(self):
            assert parse(HEADER) == parse(HEADER + "\n") == []

        def test_takes_a_header_that_adds_the_count_column(self):
            assert parse(one_row('"/a"', "", "", "3", header=WITH_A_COUNT)) == [Row(BODY, "/a", None, None, 3)]

        @pytest.mark.parametrize(
            "header",
            ["?body\t?record\t?at", "?record\t?body\t?at\t?value", "?body\t?record\t?at\t?value\t?kind", "", "body"],
            ids=["a column fewer", "the columns out of order", "an unknown column", "nothing", "no question marks"],
        )
        def test_refuses_a_header_that_is_not_the_columns_in_order(self, header):
            said = refused(header + "\n")
            assert said.startswith("line 1 is ")
            assert '"?body\\t?record\\t?at\\t?value"' in said and "?count" in said

    class TestGivenALineEnding:
        def test_ignores_a_carriage_return_before_a_line_feed_and_the_last_line_feed(self):
            text = f'{HEADER}\r\n<{BODY}>\t"/a"\t\t\r\n'
            assert parse(text) == [Row(BODY, "/a", None, None, None)]

        def test_refuses_an_empty_line_between_rows(self):
            assert refused(f'{HEADER}\n<{BODY}>\t"/a"\t\t\n\n<{BODY}>\t"/b"\t\t\n').startswith("line 3 has 1 cell(s)")

    class TestGivenARowWithTheWrongNumberOfCells:
        def test_refuses_a_row_whose_empty_last_cells_lost_their_tabs(self):
            assert refused(f'{HEADER}\n<{BODY}>\t"/a"\n') == (
                "line 2 has 2 cell(s) separated by tabs, where the header has 4"
            )

        def test_refuses_a_row_with_a_cell_more(self):
            assert "line 2 has 5 cell(s) separated by tabs, where the header has 4" in refused(
                f'{HEADER}\n<{BODY}>\t"/a"\t\t\t\n'
            )

    class TestGivenTheBodyCell:
        @pytest.mark.parametrize(
            "cell",
            ["", "<>", "ex:gap", f'"{BODY}"', "<a b>", '<a"b>', f"<{BODY}", "relative"],
            ids=["empty", "no IRI", "a prefixed name", "a string", "a space", "a quote", "no closing bracket", "bare"],
        )
        def test_refuses_what_is_not_an_iri_in_angle_brackets(self, cell):
            assert "line 2: " in refused(f'{HEADER}\n{cell}\t"/a"\t\t\n')

    class TestGivenTheRecordCell:
        def test_requires_it_and_reads_the_empty_string_as_the_root_pointer(self):
            assert parse(f'{HEADER}\n<{BODY}>\t""\t\t\n')[0].record == ""
            assert "line 2: " in refused(f"{HEADER}\n<{BODY}>\t\t\t\n")

        def test_refuses_an_unquoted_one(self):
            said = refused(f"{HEADER}\n<{BODY}>\t/a\t\t\n")
            assert said == 'line 2: "/a" is not a quoted string'

    class TestGivenTheAtCell:
        def test_reads_an_empty_cell_as_no_refinement_and_the_empty_string_as_one(self):
            rows = parse(f'{HEADER}\n<{BODY}>\t"/a"\t\t\n<{BODY}>\t"/a"\t""\t\n')
            assert [row.at for row in rows] == [None, ""]

    class TestGivenAQuotedString:
        @pytest.mark.parametrize(
            ("written", "read"),
            [
                (r'"a\tb"', "a\tb"),
                (r'"a\nb"', "a\nb"),
                (r'"a\rb"', "a\rb"),
                (r'"a\"b"', 'a"b'),
                (r'"a\\b"', "a\\b"),
                (r'"a\bb"', "a\bb"),
                (r'"a\fb"', "a\fb"),
                (r'"a\'b"', "a'b"),
                (r'"é"', "é"),
                (r'"\U0001F600"', "\U0001f600"),
                ('"é 中"', "é 中"),
            ],
        )
        def test_reads_each_escape_and_leaves_every_other_character_as_it_is(self, written, read):
            assert parse(one_row(written, "", ""))[0].record == read

        @pytest.mark.parametrize(
            "written",
            ['"a"b"', r'"\x"', r'"\u12"', r'"\UD800DC00"', '"a\\"', '"unclosed', 'a"', "'single'"],
            ids=[
                "a bare quote",
                "an unknown escape",
                "a short \\u",
                "no character",
                "a lone backslash",
                "no end",
                "no start",
                "single quotes",
            ],
        )
        def test_refuses_what_is_not_one(self, written):
            assert "line 2: " in refused(one_row(written, "", ""))

    class TestGivenTheValueCell:
        def test_reads_an_empty_cell_as_no_value_and_a_quoted_empty_string_as_the_empty_string(self):
            assert [row.value for row in parse(one_row('"/a"', "", "") + f'<{BODY}>\t"/a"\t\t""\n')] == [
                None,
                Literal(""),
            ]

        @pytest.mark.parametrize(
            ("cell", "term"),
            [
                ('"x"', Literal("x")),
                (
                    '"1234567893"^^<http://hl7.org/fhir/sid/us-npi>',
                    Literal("1234567893", datatype=URIRef("http://hl7.org/fhir/sid/us-npi")),
                ),
                ('"6"^^<http://www.w3.org/2001/XMLSchema#integer>', Literal("6", datatype=XSD.integer)),
                ('"bonjour"@fr', Literal("bonjour", lang="fr")),
                ('"bonjour"@FR-ca', Literal("bonjour", lang="fr-ca")),
                ("<urn:example:somewhere>", URIRef("urn:example:somewhere")),
                ('"a\\tb\\"c"^^<urn:example:t>', Literal('a\tb"c', datatype=URIRef("urn:example:t"))),
                ('"a\\tb"@en', Literal("a\tb", lang="en")),
                ('"x"^^<http://www.w3.org/2001/XMLSchema#string>', Literal("x")),
            ],
        )
        def test_reads_each_term_as_n_triples_writes_it(self, cell, term):
            assert parse(one_row('"/a"', "", cell))[0].value == term

        def test_keeps_a_plain_string_a_typed_one_and_an_iri_apart(self):
            values = [
                parse(one_row('"/a"', "", cell))[0].value
                for cell in ('"6"', '"6"^^<http://www.w3.org/2001/XMLSchema#integer>', "<urn:x:6>", '"6"@en')
            ]
            assert len(set(values)) == 4

        @pytest.mark.parametrize(
            "cell",
            [
                "6",
                "true",
                "x",
                '"6"^^integer',
                '"6"^^<>',
                '"6"^^<a b>',
                '"x"@',
                '"x"@1',
                '"x"@en_US',
                '"x" y',
                "<a b>",
                "<>",
                "_:b",
            ],
            ids=[
                "a bare number",
                "a bare word",
                "a bare letter",
                "a prefixed datatype",
                "an empty datatype",
                "a datatype with a space",
                "an empty tag",
                "a tag starting with a digit",
                "a tag with an underscore",
                "text after the quote",
                "an IRI with a space",
                "an empty IRI",
                "a blank node",
            ],
        )
        def test_refuses_what_is_none_of_them(self, cell):
            assert "line 2: " in refused(one_row('"/a"', "", cell))

    class TestGivenTheCountCell:
        @pytest.mark.parametrize(("cell", "count"), [("", None), ("1", None), ("2", 2), ("10", 10)])
        def test_reads_a_count_of_one_as_no_count(self, cell, count):
            assert parse(one_row('"/a"', "", "", cell, header=WITH_A_COUNT))[0].count == count

        @pytest.mark.parametrize("cell", ["0", "-1", "two", "2.0", "+2", '"2"', " 2"])
        def test_refuses_what_is_no_positive_integer_written_bare(self, cell):
            assert (
                refused(one_row('"/a"', "", "", cell, header=WITH_A_COUNT)) == f"line 2: {json.dumps(cell)} is no count"
            )

    class TestGivenTheSameFindingWrittenTwice:
        def test_keeps_both_rows_and_their_order_matters_to_nothing(self):
            text = one_row('"/a"', "", "") + f'<{BODY}>\t"/a"\t\t\n'
            assert len(parse(text)) == 2

    class TestGivenAFileOfTheTableTheBridgesReadTo:
        def test_has_a_verdict_for_each_file_of_the_folder_and_a_file_for_each_verdict(self):
            assert sorted(VERDICTS) == sorted(file.name for file in TABLE.glob("*.tsv"))

        @pytest.mark.parametrize("name", sorted(VERDICTS))
        def test_reads_it_as_its_verdict_says(self, name):
            verdict = VERDICTS[name]
            if "refused_at_line" in verdict:
                with pytest.raises(RowsFileError, match=rf"^line {verdict['refused_at_line']}(?!\d)"):
                    parse_file(TABLE / name)
                return
            rows = [
                {
                    "body": row.body,
                    "record": row.record,
                    "at": row.at,
                    "value": written_as_in_the_table(row.value),
                    "count": row.count,
                }
                for row in parse_file(TABLE / name)
            ]
            assert rows == verdict["reads_as"]

    class TestGivenAFileOnDisk:
        def test_reads_a_carriage_return_inside_a_quoted_cell_as_text(self, tmp_path):
            file = tmp_path / "rows.tsv"
            file.write_bytes(f'{HEADER}\n<{BODY}>\t"a\rb"\t\t\n'.encode())
            assert [row.record for row in parse_file(file)] == ["a\rb"]

        def test_refuses_a_file_whose_lines_end_in_a_carriage_return_alone(self, tmp_path):
            file = tmp_path / "rows.tsv"
            file.write_bytes(f'{HEADER}\r<{BODY}>\t"/a"\t\t\r'.encode())
            with pytest.raises(RowsFileError, match=r"^line 1 is "):
                parse_file(file)

        def test_is_read_as_rows_by_what_the_checks_select_with(self, tmp_path):
            file = tmp_path / "rows.tsv"
            file.write_bytes(f'{HEADER}\n<{BODY}>\t"a\rb"\t\t\n'.encode())
            assert [row.record for row in rows_in(file)] == ["a\rb"]
