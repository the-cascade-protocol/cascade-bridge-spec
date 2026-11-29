"""The page a reader browses an adapter on, built from an adapter checkout."""

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import adapter_explorer

REPOSITORY = "https://github.com/example/example-adapter"
REPORT = "https://example.org/conformance/tests/example-adapter/"
SYNTHETIC_JSON_ADAPTER = Path(__file__).resolve().parents[2] / "fixtures" / "synthetic-json-adapter"
SEE_ALSO = "<http://www.w3.org/2000/01/rdf-schema#seeAlso>"
THE_GAP = "<https://example.org/synthetic-adapter/v1#no-term-for-a-free-text-note>"
THE_ISSUE = "https://github.com/example/example-adapter/issues/7"

A_LIST = """# the types of an invented list
Note = 1.2.3

Note/text\tthe tab ends this line, so this is no part of it
Note/author/name # a comment after a space
Note/title#kept
*/templateId/@extension
Note/body/**
Other/x
"""
TESTS = """import test from "node:test";
test("Note/text is the note's text", () => {});
test("Note/text: a blank one is not carried", () => {});
test("Note/text/extra says nothing of Note/text", () => {});
test("A Note/text in the middle of a name says nothing of it", () => {});
test('Note/author/name says \\'who\\' wrote it', () => {});
test("Note/title#kept is kept as written", () => {});
"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def committed(folder):
    git = [
        "git",
        "-C",
        str(folder),
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.org",
        "-c",
        "commit.gpgsign=false",
    ]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "an adapter"], check=True)
    return subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def the_synthetic_adapter_without_its_accounting(folder, carried=None, tests=None):
    """A copy of the synthetic JSON adapter, its accounting removed from the crate, a gap given an issue, a list of
    its own where one is given, and the tests where they are."""
    shutil.copytree(SYNTHETIC_JSON_ADAPTER, folder)
    crate_file = folder / "ro-crate-metadata.json"
    crate = json.loads(crate_file.read_text(encoding="utf-8"))
    for node in crate["@graph"]:
        node.pop("bridge:sourceAccounting", None)
    write(crate_file, json.dumps(crate, indent=2))
    (folder / "vocab" / "example-accounting.ttl").unlink()
    with (folder / "vocab" / "example-gaps.ttl").open("a", encoding="utf-8") as gaps:
        gaps.write(f"\n{THE_GAP} {SEE_ALSO} <{THE_ISSUE}> .\n")
    if carried is not None:
        (folder / "vocab" / "example-carried.txt").write_bytes(carried.replace("\n", "\r\n").encode("utf-8"))
    for name, text in (tests or {}).items():
        write(folder / "tests" / name, text)
    return committed(folder)


class Explorer:
    def __init__(self, out, commit):
        self.out = out
        self.commit = commit
        self.page = (out / "index.html").read_text(encoding="utf-8")

    def view(self, id_):
        return re.search(rf'<article class="view" id="{re.escape(id_)}">(.*?)</article>', self.page, re.S)[1]

    def lines(self, type_):
        """Each line of a type's page as written, whether it says it holds everything inside it, and what the page
        says of it besides."""
        found = []
        for item in re.findall(r"<li>(.*?)</li>", self.view(f"type-{type_}"), re.S):
            said = [html.unescape(text) for text in re.findall(r'<span class="said">([^<]*)</span>', item)]
            found.append((re.search(r"<code>([^<]*)</code>", item)[1], "everything inside it" in item, said))
        return found

    def types(self):
        return [html.unescape(type_) for type_ in re.findall(r'<a href="#type-([^"]*)">', self.view("paths"))]

    def style(self):
        return self.page.split("<style>")[1].split("</style>")[0]

    def case(self, number):
        return json.loads((self.out / "cases" / f"{number}.json").read_text(encoding="utf-8"))


def explore(tmp_path_factory, *more, **given):
    adapter = tmp_path_factory.mktemp("adapter") / "adapter"
    commit = the_synthetic_adapter_without_its_accounting(adapter, **given)
    out = tmp_path_factory.mktemp("explorer")
    adapter_explorer.main([str(adapter), "--repository", REPOSITORY, "--report", REPORT, "--out", str(out), *more])
    return Explorer(out, commit)


@pytest.fixture(scope="module")
def explorer(tmp_path_factory):
    return explore(tmp_path_factory)


@pytest.fixture(scope="module")
def explorer_of_a_list_in_every_way_it_may_be_written(tmp_path_factory):
    return explore(tmp_path_factory, carried=A_LIST, tests={"notes.test.mjs": TESTS})


@pytest.fixture(scope="module")
def explorer_run_as_the_site_runs_it(tmp_path_factory):
    return explore(
        tmp_path_factory,
        "--vocabulary",
        str(tmp_path_factory.mktemp("vocabulary")),
        "--way-back",
        "Adapters",
        "../index.html",
        "--stylesheet",
        "https://fonts.example/faces.css",
        "--stylesheet",
        "../../site.css",
    )


class TestAnAdaptersExplorer:
    """An adapter's explorer · scripts/adapter_explorer.py

    One page per adapter, for a reader asking what the adapter carries of a type, drawn from its list of carried fields.
    """

    class TestGivenAnAdapterWithAListOfCarriedFields:
        def test_writes_a_page_of_each_type_the_list_names_with_its_lines_in_the_files_order(self, explorer):
            assert explorer.types() == ["bundle", "entry", "listing", "record", "set"]
            assert [line for line, _, _ in explorer.lines("record")] == [
                "record/accession",
                "record/contained/id",
                "record/contained/label",
                "record/contained/status",
                "record/label",
                "record/lastUpdated",
                "record/status",
                "record/version",
            ]

        def test_opens_what_it_carries_and_not_carried_at_the_addresses_the_website_links_to(self, explorer):
            assert "<h1>What it carries</h1>" in explorer.view("paths")
            assert "cascade-bridge coverage" in explorer.view("not-carried")
            assert "verdict" not in explorer.page

        def test_lists_its_gaps_with_the_issues_that_track_them(self, explorer):
            gaps = explorer.view("gaps")
            assert "no term for a free-text note" in gaps
            assert f'<a href="{THE_ISSUE}">example-adapter#7</a>' in gaps

        def test_lists_its_test_cases_and_writes_each_with_its_files_linked_at_the_commit(self, explorer):
            case = explorer.case(1)
            assert f"<summary>{case['name']}</summary>" in explorer.view("cases")
            assert case["input"]["link"] == f"{REPOSITORY}/blob/{explorer.commit}/{case['input']['file']}"
            assert case["input"]["text"] == (SYNTHETIC_JSON_ADAPTER / case["input"]["file"]).read_text(encoding="utf-8")
            assert {"expectedGraph", "expectedFindings"} <= case.keys()

        def test_names_its_version_and_commit_in_the_header(self, explorer):
            header = explorer.page.split("</header>")[0]
            assert "0.1.0" in header
            assert f"{REPOSITORY}/tree/{explorer.commit}" in header
            assert explorer.commit[:7] in header

        def test_says_nothing_of_a_line_that_no_test_is_named_after(self, explorer):
            assert 'class="said"' not in explorer.page

    class TestGivenAListWrittenInEveryWayTheReaderAccepts:
        def test_reads_the_lines_of_a_type_without_a_comment_a_blank_line_or_what_a_tab_ends(
            self, explorer_of_a_list_in_every_way_it_may_be_written
        ):
            explorer = explorer_of_a_list_in_every_way_it_may_be_written
            assert explorer.types() == ["Note", "*", "Other"]
            assert [line for line, _, _ in explorer.lines("Note")] == [
                "Note/text",
                "Note/author/name",
                "Note/title#kept",
                "Note/body/**",
            ]

        def test_names_a_type_with_the_id_a_name_line_gives_it(self, explorer_of_a_list_in_every_way_it_may_be_written):
            explorer = explorer_of_a_list_in_every_way_it_may_be_written
            assert "<code>Note</code> <code>1.2.3</code>" in explorer.view("type-Note")
            assert "1.2.3" in explorer.view("paths")
            assert "any type" in explorer.view("type-*")

        def test_marks_a_line_ending_in_two_stars_as_and_everything_inside_it(
            self, explorer_of_a_list_in_every_way_it_may_be_written
        ):
            lines = explorer_of_a_list_in_every_way_it_may_be_written.lines("Note")
            assert [line for line, everything, _ in lines if everything] == ["Note/body/**"]

        def test_shows_under_a_line_what_the_names_of_the_tests_that_begin_with_it_say_after_it(
            self, explorer_of_a_list_in_every_way_it_may_be_written
        ):
            lines = explorer_of_a_list_in_every_way_it_may_be_written.lines("Note")
            assert {line: said for line, _, said in lines} == {
                "Note/text": ["is the note's text", "a blank one is not carried"],
                "Note/author/name": ["says 'who' wrote it"],
                "Note/title#kept": ["is kept as written"],
                "Note/body/**": [],
            }

    class TestGivenTheArgumentsTheSitePasses:
        def test_links_each_stylesheet_ahead_of_its_own_in_the_order_given(self, explorer_run_as_the_site_runs_it):
            head = explorer_run_as_the_site_runs_it.page.split("</head>")[0]
            assert re.findall(r'<link rel="stylesheet" href="([^"]*)">', head) == [
                "https://fonts.example/faces.css",
                "../../site.css",
            ]
            assert head.index("../../site.css") < head.index("<style>")

        def test_links_back_from_the_bar(self, explorer_run_as_the_site_runs_it):
            page = explorer_run_as_the_site_runs_it.page
            assert '<a href="../index.html">Adapters</a>' in page.split("<nav>")[1].split("</nav>")[0]

        def test_links_nothing_without_them(self, explorer):
            assert 'rel="stylesheet"' not in explorer.page
            assert "../index.html" not in explorer.page

        def test_says_which_adapter_names_no_list_of_carried_fields(self, tmp_path):
            adapter = tmp_path / "adapter"
            the_synthetic_adapter_without_its_accounting(adapter)
            crate_file = adapter / "ro-crate-metadata.json"
            write(crate_file, crate_file.read_text(encoding="utf-8").replace("bridge:carriedFields", "bridge:other"))
            with pytest.raises(SystemExit, match="adapter names no bridge:carriedFields"):
                adapter_explorer.main(
                    [str(adapter), "--repository", REPOSITORY, "--report", REPORT, "--out", str(tmp_path / "out")]
                )

        def test_writes_into_an_empty_folder_only(self, tmp_path):
            write(tmp_path / "held", "a file")
            with pytest.raises(SystemExit):
                adapter_explorer.main(
                    [
                        str(SYNTHETIC_JSON_ADAPTER),
                        "--repository",
                        REPOSITORY,
                        "--report",
                        REPORT,
                        "--out",
                        str(tmp_path),
                    ]
                )

    class TestTheStylesheet:
        def test_falls_back_to_the_values_the_sites_stylesheet_gives_its_tokens(self, explorer):
            """falls back to the values the site's stylesheet gives its tokens

            A change to a fallback here is a pair with cascade-runtime-js: its check of the stylesheet, which fails every
            docs-site build where a fallback is not the value `site.css` declares, has to change with it.
            """
            fallbacks = {}
            for name, value in re.findall(r"var\((--[\w-]+), *([^()]*(?:\([^()]*\))?[^()]*)\)", explorer.style()):
                fallbacks.setdefault(name, set()).add(value.strip())
            assert fallbacks == {
                "--ink": {"#14202a"},
                "--ink-2": {"#3a4853"},
                "--link": {"#0b6a8a"},
                "--link-hover": {"#084f68"},
                "--mono": {"'IBM Plex Mono', ui-monospace, 'SFMono-Regular', Menlo, monospace"},
                "--muted": {"#5a6873"},
                "--paper": {"#f6f7f8"},
                "--pencil": {"#b4410c"},
                "--rule": {"#c9d1d6"},
                "--rule-soft": {"#e3e8eb"},
                "--sans": {"'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"},
                "--serif": {"'Newsreader', Georgia, 'Times New Roman', serif"},
            }
