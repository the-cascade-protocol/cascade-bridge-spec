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
    "measures missing": (without_member("measures"), "inputs[0].measures: is missing"),
    "an id repeated": (repeated, "appears 2 times"),
    "an id without the crate's prefix": (with_member("id", "other-example-0001"), "id does not start with"),
    "an envelope naming no envelope": (
        with_member("envelope", "ro-crate-metadata.json#envelope-nothing"),
        "names no bridge:Envelope of the crate",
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

    class TestGivenAManifestAtFaultInOneWay:
        @pytest.mark.parametrize("edit, wanted", REFUSED.values(), ids=REFUSED.keys())
        def test_reports_a_manifest_fault(self, package, edit, wanted):
            said = said_of(package, edit)
            assert any(wanted in message for message in said), said

    class TestGivenAnAdapterWithNoBenchManifest:
        def test_reports_nothing_for_an_adapter_with_no_bench_manifest(self, package):
            shutil.rmtree(package.path / "bench")
            assert list(bench_inputs.faulty(package.crate)) == []
