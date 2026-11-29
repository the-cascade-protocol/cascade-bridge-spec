import copy
import json
import shutil

import pytest

import bench_inputs

MANIFEST = "bench/manifest.json"


def with_member(name, value):
    def edit(manifest, package):
        manifest["inputs"][0][name] = value

    return edit


def without_member(name):
    def edit(manifest, package):
        del manifest["inputs"][0][name]

    return edit


def repeated(manifest, package):
    manifest["inputs"].append(copy.deepcopy(manifest["inputs"][0]))


REFUSED = {
    "measures missing": (without_member("measures"), "inputs[0].measures: is missing; wanted at least one"),
    "an id repeated": (repeated, "id synthetic-example-example-0001 appears 2 times; wanted each id once"),
    "an id without the crate's prefix": (
        with_member("id", "other-example-0001"),
        "id does not start with synthetic-example-, the crate's identifier and a hyphen",
    ),
    "an envelope naming no envelope": (
        with_member("envelope", "ro-crate-metadata.json#envelope-nothing"),
        "names no bridge:Envelope of the crate; wanted one of ro-crate-metadata.json#envelope-record, "
        "ro-crate-metadata.json#envelope-set",
    ),
    "an empty description": (
        with_member("description", ""),
        "inputs[0].description: '' should be non-empty; wanted a sentence saying what the input is",
    ),
    "onPullRequests yes": (
        with_member("onPullRequests", "yes"),
        "inputs[0].onPullRequests: 'yes' is not of type 'boolean'; wanted true or false",
    ),
    "a path with ..": (
        with_member("path", "bench/../bench/example-0001.xml.gz"),
        "inputs[0].path: 'bench/../bench/example-0001.xml.gz' should not be valid under",
    ),
    "a measure named timeout": (
        with_member("measures", ["convert", "timeout"]),
        "inputs[0].measures[1]: 'timeout' should not be valid under {'enum': ['timeout', 'refused']}; "
        "wanted at least one distinct lower-case segment, none of them timeout or refused",
    ),
}


def said_of(package, edit):
    manifest = json.loads((package.path / MANIFEST).read_text(encoding="utf-8"))
    edit(manifest, package)
    package.write(MANIFEST, json.dumps(manifest))
    return list(bench_inputs.faulty(package.crate))


class TestBenchmarkInputsAnAdapterOffers:
    """Benchmark inputs an adapter offers · adapter/profile/must/bench_inputs.py, bench/manifest.json

    An adapter may list inputs to measure a Bridge on. Where it does, each follows the manifest schema, and ids are unique
    and carry the crate's prefix.
    """

    class TestGivenTheManifestTheSyntheticAdapterCommits:
        def test_reports_nothing_for_the_manifest_the_synthetic_adapter_commits(self, crate):
            assert list(bench_inputs.faulty(crate)) == []

    class TestGivenAManifestAtFaultInOneWay:
        @pytest.mark.parametrize("edit, wanted", REFUSED.values(), ids=REFUSED.keys())
        def test_reports_a_manifest_fault_and_says_what_was_wanted(self, package, edit, wanted):
            said = said_of(package, edit)
            assert any(wanted in message for message in said), said

    class TestGivenAnAdapterWithNoBenchManifest:
        def test_reports_nothing_for_an_adapter_with_no_bench_manifest(self, package):
            shutil.rmtree(package.path / "bench")
            assert list(bench_inputs.faulty(package.crate)) == []
