"""Builds an adapter's explorer, one page a reader browses the adapter on:

    python3 scripts/adapter_explorer.py <adapter> --repository <url> --report <url> \\
        [--way-back <label> <url>] [--stylesheet <url>]... --out <folder>

<adapter> is a git checkout of an adapter; --repository is the adapter's repository on the web, where the page links
each file at the checkout's commit; --report is the adapter's conformance report; --way-back names the page the
explorer was reached from, which the page links in its bar; each --stylesheet is linked ahead of the
page's own, which reads the site's tokens by name and falls back to the site's values. Writes index.html and
cases/<n>.json (a test case, read when a reader opens it) into <folder>.
"""

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from rdflib import RDF, RDFS, SKOS, Graph, Literal, URIRef

SPEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SPEC / "adapter" / "profile"))

from _terms import BRIDGE, MF, SCHEMA

# a line's content: up to a TAB, or a "#" that starts the line or follows a space (as carried.rs reads it)
CONTENT_OF_A_LINE = re.compile(r"(?:[^\t#]|(?<=\S)#)*")
TEST_NAME = re.compile(r"""\b(?:test|it)\(\s*(["'`])((?:\\.|(?!\1).)*)\1""")
NOT_CARRIED = (
    "A field that is not on the list is not carried. To see what an adapter's schema has beyond its list, run "
    "<code>cascade-bridge coverage &lt;adapter-dir&gt;</code>; at import, the count says what a document held."
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("adapter", type=Path)
    parser.add_argument("--vocabulary", type=Path, help="accepted and not read")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--way-back", nargs=2, metavar=("LABEL", "URL"))
    parser.add_argument("--stylesheet", action="append", default=[], metavar="URL")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    out = arguments.out
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty; the explorer is written into an empty folder")
    adapter = Adapter(arguments.adapter, arguments.repository.rstrip("/"))
    cases = read_cases(adapter)
    (out / "cases").mkdir(parents=True, exist_ok=True)
    for number, case in enumerate(cases, 1):
        (out / "cases" / f"{number}.json").write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    text = page(adapter, cases, arguments)
    (out / "index.html").write_text(text, encoding="utf-8")


def path_of(iri):
    return Path(url2pathname(urlparse(str(iri)).path))


def english(graph, subject, predicate):
    values = list(graph.objects(subject, predicate))
    for value in values:
        if isinstance(value, Literal) and value.language in ("en", None):
            return str(value)
    return str(values[0]) if values else None


def local_name(iri):
    return re.split(r"[#/]", str(iri))[-1]


class Adapter:
    def __init__(self, folder, repository):
        self.folder = folder.resolve()
        self.commit = subprocess.run(
            ["git", "-C", str(self.folder), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip()
        self.tree = f"{repository}/tree/{self.commit}"
        self.blob = f"{repository}/blob/{self.commit}/"
        crate_file = self.folder / "ro-crate-metadata.json"
        crate = json.loads(crate_file.read_text(encoding="utf-8"))
        context = [part for part in crate["@context"] if isinstance(part, dict)]
        crate["@context"] = [{"@vocab": str(SCHEMA)}, *context]
        self.crate = Graph().parse(data=json.dumps(crate), format="json-ld", base=crate_file.as_uri())
        (self.root,) = self.crate.subjects(RDF.type, BRIDGE.Adapter)
        self.gaps = Graph().parse(self.file(BRIDGE.gapScheme), format="turtle")
        manifest = self.file(BRIDGE.testManifest)
        self.manifest = Graph().parse(manifest, format="turtle", publicID=manifest.as_uri())
        self.manifest_iri = URIRef(manifest.as_uri())
        self.carried = self.file(BRIDGE.carriedFields)

    def value(self, predicate):
        return str(self.crate.value(self.root, predicate) or "")

    def file(self, predicate):
        iri = self.crate.value(self.root, predicate)
        if iri is None:
            sys.exit(f"the crate of {self.folder.name} names no {predicate.n3(self.crate.namespace_manager)}")
        return path_of(iri)

    def relative(self, path):
        return path.resolve().relative_to(self.folder).as_posix()

    def types(self):
        """The types the list of carried fields names, each with its lines in the file's order, and the id each
        `Name = id` line gives a name."""
        types, ids = {}, {}
        for written in self.carried.read_text(encoding="utf-8").split("\n"):
            line = CONTENT_OF_A_LINE.match(written)[0].rstrip()
            name, equals, id_ = line.partition(" = ")
            if equals:
                ids[name] = id_
            elif line:
                types.setdefault(line.split("/")[0], []).append(line)
        return types, ids

    def test_names(self):
        return [
            re.sub(r"\\(.)", r"\1", name)
            for file in sorted((self.folder / "tests").glob("**/*.test.*js"))
            for _, name in TEST_NAME.findall(file.read_text(encoding="utf-8"))
        ]


def read_cases(adapter):
    cases = []
    head = adapter.manifest.value(adapter.manifest_iri, MF.entries)
    for test in [] if head is None else adapter.manifest.items(head):
        action, result = adapter.manifest.value(test, MF.action), adapter.manifest.value(test, MF.result)
        if result is None or adapter.manifest.value(result, BRIDGE.expectedGraph) is None:
            continue
        iris = {
            "input": adapter.manifest.value(action, BRIDGE.input),
            "expectedGraph": adapter.manifest.value(result, BRIDGE.expectedGraph),
            "expectedFindings": adapter.manifest.value(result, BRIDGE.expectedFindings)
            or adapter.manifest.value(result, BRIDGE.expectedFindingRows),
        }
        case = {"name": str(adapter.manifest.value(test, MF.name) or local_name(test))}
        case["comment"] = english(adapter.manifest, test, RDFS.comment)
        for role, iri in iris.items():
            if iri is not None and path_of(iri).is_file():
                file = adapter.relative(path_of(iri))
                case[role] = {
                    "file": file,
                    "link": adapter.blob + file,
                    "text": path_of(iri).read_bytes().decode("utf-8"),
                }
        cases.append(case)
    return cases


def e(text):
    return html.escape(str(text), quote=True)


def link(href, text):
    return f'<a href="{e(href)}">{text}</a>'


def issue_name(url):
    parts = urlparse(url).path.strip("/").split("/")
    return f"{parts[1]}#{parts[3]}" if len(parts) == 4 else url


def said_of(line, names):
    """What a test says of a line: the rest of the name of each test that begins with it."""
    return [name[len(line) + 1 :].lstrip() for name in names if name.startswith((line + " ", line + ":"))]


def type_view(name, lines, ids, names):
    items = "".join(
        f"<li><code>{e(line)}</code>"
        + (" and everything inside it" if line.endswith("/**") else "")
        + "".join(f'<span class="said">{e(said)}</span>' for said in said_of(line, names))
        + "</li>"
        for line in lines
    )
    heading = f"<code>{e(name)}</code>" + (f" <code>{e(ids[name])}</code>" if name in ids else "")
    heading += ", any type" if name == "*" else ""
    return (
        f'<article class="view" id="type-{e(name)}"><div class="insp">'
        f'<p class="crumbs">{link("#paths", "what it carries")} / <b>{e(name)}</b></p>'
        f'<h1>{heading}</h1><ul class="lines">{items}</ul></div></article>'
    )


def page(adapter, cases, arguments):
    types, ids = adapter.types()
    names = adapter.test_names()
    name, identifier, version = (
        adapter.value(SCHEMA.name),
        adapter.value(SCHEMA.identifier),
        adapter.value(SCHEMA.version),
    )
    at = link(adapter.tree, f"<code>{e(adapter.commit[:7])}</code>")
    figures = f"{len(types)} types and {sum(map(len, types.values()))} lines"
    rows = "".join(
        f"<tr><td>{link('#type-' + type_, f'<code>{e(type_)}</code>')}"
        + (f" <code>{e(ids[type_])}</code>" if type_ in ids else "")
        + f'</td><td class="fig">{len(lines)}</td></tr>'
        for type_, lines in types.items()
    )
    gaps = "".join(
        f"<tr><td>{e(label)}</td><td>{', '.join(link(issue, e(issue_name(issue))) for issue in issues)}</td></tr>"
        for label, issues in sorted(
            (
                english(adapter.gaps, iri, SKOS.prefLabel) or local_name(iri),
                sorted(str(issue) for issue in adapter.gaps.objects(iri, RDFS.seeAlso)),
            )
            for iri in set(adapter.gaps.subjects(SKOS.inScheme, None))
        )
    )
    listed = "".join(
        f'<details data-case="cases/{number}.json"><summary>{e(case["name"])}</summary>'
        + (f"<p>{e(case['comment'])}</p>" if case["comment"] else "")
        + "</details>"
        for number, case in enumerate(cases, 1)
    )
    views = [
        f'<article class="view" id="overview"><div class="insp"><h1>{e(name)}</h1>'
        f'<p class="sub"><code>{e(identifier)}</code> {e(version)} at {at}</p>'
        f"<p>It carries {figures}, listed in {link(adapter.blob + adapter.relative(adapter.carried), 'its list of carried fields')}. "
        f"{len(cases)} test cases of a conversion hold it to what it makes.</p></div></article>",
        f'<article class="view" id="paths"><div class="insp"><h1>What it carries</h1>'
        f'<table class="et"><thead><tr><th>type</th><th class="fig">lines</th></tr></thead><tbody>{rows}</tbody></table>'
        "</div></article>",
        *(type_view(type_, lines, ids, names) for type_, lines in types.items()),
        f'<article class="view" id="not-carried"><div class="insp"><h1>Not carried</h1><p>{NOT_CARRIED}</p></div></article>',
        f'<article class="view" id="gaps"><div class="insp"><h1>Gaps</h1><table class="et"><tbody>{gaps}</tbody></table>'
        "</div></article>",
        f'<article class="view" id="cases"><div class="insp"><h1>Test cases</h1>{listed}</div></article>',
    ]
    stops = "".join(
        f'<a class="stop" href="#{target}">{label}</a>'
        for target, label in (
            ("overview", "Overview"),
            ("paths", "What it carries"),
            ("not-carried", "Not carried"),
            ("gaps", "Gaps"),
            ("cases", "Test cases"),
        )
    )
    back = link(arguments.way_back[1], e(arguments.way_back[0])) if arguments.way_back else ""
    steps = ([f"← {back}"] if back else []) + [link(arguments.report, "Its conformance report")]
    linked = "".join(f'<link rel="stylesheet" href="{e(href)}">\n' for href in arguments.stylesheet)
    style = Path(__file__).with_suffix(".css").read_text(encoding="utf-8")
    script = Path(__file__).with_suffix(".js").read_text(encoding="utf-8")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)}: an adapter explorer</title>
{linked}<style>{style}</style>
</head>
<body class="adapter-explorer">
<header class="top">
<span class="brand">Adapter explorer</span>
<span class="who">{e(name)}</span>
<span class="addr"><code>{e(identifier)}</code> · {e(version)} · {at}</span>
</header>
<nav>
<div class="stops">{stops}</div>
<p class="stepline">{" · ".join(steps)}</p>
</nav>
<main id="views">
{chr(10).join(views)}
</main>
<script>{script}</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
