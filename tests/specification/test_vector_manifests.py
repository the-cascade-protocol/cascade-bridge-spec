import shutil
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Namespace, URIRef

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "fixtures"
VECTORS = ["lift", "versioning", "library"]

MF = Namespace("http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#")


def manifest_of(directory):
    manifest = directory.resolve() / "manifest.ttl"
    assert manifest.is_file(), f"{manifest} is not there"
    return manifest, Graph().parse(manifest, format="turtle", publicID=manifest.as_uri())


def unaccounted(directory):
    directory = directory.resolve()
    manifest, graph = manifest_of(directory)
    base = directory.as_uri() + "/"
    listed = set(graph.items(graph.value(URIRef(manifest.as_uri()), MF.entries)))
    problems = [
        f"{entry} is not in mf:entries"
        for entry in sorted(set(graph.subjects(MF.name, None)))
        if entry not in listed or (entry, RDF.type, None) not in graph
    ]
    named = set()
    for iri in sorted({o for o in graph.objects() if isinstance(o, URIRef) and str(o).startswith(base)}):
        name = str(iri).removeprefix(base)
        if "#" in name:
            continue
        named.add(name)
        if "/" in name or not (directory / name).is_file():
            problems.append(f"{iri} is named, not a file in {directory.name}")
    for path in sorted(directory.iterdir()):
        if path.name != "manifest.ttl" and path.name not in named:
            problems.append(f"{path.name} is a vector no entry names")
    return problems


class TestManifestsThatListTheVectors:
    """Manifests that list the vectors · fixtures/*/manifest.ttl

    Each folder of vectors has a manifest that names every test in it, the files the test reads and what it expects.
    """

    class TestGivenAFolderOfVectors:
        @pytest.mark.parametrize("vectors", VECTORS)
        def test_leaves_no_test_unlisted_and_no_file_unnamed_or_missing(self, vectors):
            """leaves no test unlisted and no file unnamed or missing

            Every entry with an `mf:name` is typed and in `mf:entries`; every file the manifest names is in the folder;
            every file in the folder is named.
            """
            assert unaccounted(FIXTURES / vectors) == []


class TestChecksOfTheCheckOnAManifestsFiles:
    """Checks of the check on a manifest's files · tests/specification/test_vector_manifests.py"""

    class TestUnaccounted:
        """`unaccounted()`"""

        def test_reports_a_file_that_no_entry_names(self, tmp_path):
            lift = shutil.copytree(FIXTURES / "lift", tmp_path / "lift")
            (lift / "unnamed.xml").write_text("<unnamed/>", encoding="utf-8")
            assert "unnamed.xml is a vector no entry names" in unaccounted(lift)

        def test_reports_an_entry_naming_a_file_that_is_not_there(self, tmp_path):
            lift = shutil.copytree(FIXTURES / "lift", tmp_path / "lift")
            (lift / "cdata.xml").unlink()
            assert any("cdata.xml is named, not a file in lift" in problem for problem in unaccounted(lift))
