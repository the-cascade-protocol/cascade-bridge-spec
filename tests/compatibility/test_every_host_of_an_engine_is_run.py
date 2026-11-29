"""Each adapter on each host of each engine, an entry of its own."""

import base64
import hashlib
import io
import json
import sys
import tarfile

import pytest

from compatibility_tool import github, releases
from compatibility_world import FAKE_ENGINE, a_host, depends_on, engine_document, git, write_compatibility


def native_and_node(on_node="passed"):
    return [a_host("native"), a_host("node", canned=on_node)]


def entries(world):
    return [entry for entry in world.record()["repositories"].values() if entry["role"] == "counterpart"]


def judged(world, said, verdict):
    lines = [line for line in said.splitlines() if f": {verdict}" in line and "the library of" not in line]
    return [line.replace(str(world.root), "") for line in lines]


def released_engine(world, monkeypatch, tmp_path, vouched=True, node_path="dist", packed=None):
    """Each host of the engine at main has a build in that commit's release, and a setup that fails."""
    monkeypatch.setattr(releases, "on_a_runner_releases_serve", lambda: True)
    script = (FAKE_ENGINE / "engine.py").read_bytes()
    if packed is None:
        archive_bytes = io.BytesIO()
        with tarfile.open(fileobj=archive_bytes, mode="w:gz") as archive:
            member = tarfile.TarInfo("package/engine.py")
            member.size = len(script)
            archive.addfile(member, io.BytesIO(script))
        packed = archive_bytes.getvalue()
    assets = {"engine-linux": script, "engine-0.1.0.tgz": packed}
    for name, data in assets.items():
        (tmp_path / name).write_bytes(data)
    failing = [sys.executable, "-c", "raise SystemExit(1)"]
    hosts = [
        a_host(
            "native",
            setup=failing,
            release={
                "asset": "engine-linux",
                "path": "prebuilt/engine",
                "command": [sys.executable, "prebuilt/engine", "--canned", "passed"],
            },
        ),
        a_host(
            "node",
            setup=failing,
            command=[sys.executable, "dist/engine.py", "--canned", "passed"],
            release={"asset": "engine-*.tgz", "path": node_path},
        ),
    ]
    origin = world.origin("engine")
    write_compatibility(origin, engine_document([], host=hosts))
    git("commit", "-q", "-am", "engine: hosts with releases", cwd=origin)
    commit = git("rev-parse", "HEAD", cwd=origin)
    integrity = base64.b64encode(hashlib.sha512(assets["engine-0.1.0.tgz"]).digest()).decode()
    native = hashlib.sha256(assets["engine-linux"] if vouched else b"other bytes").hexdigest()
    world.pull_requests.releases["engine", f"build-{commit}"] = {
        "tag_name": f"build-{commit}",
        "body": f"Commit: {commit}\nIntegrity: sha512-{integrity}\nNative SHA-256: {native}\n",
        "assets": [{"name": name, "browser_download_url": (tmp_path / name).as_uri()} for name in assets],
    }
    adapter = world.clone("adapter")
    write_compatibility(adapter, {"mustPassWith": [world.url("engine")]})
    return adapter


def named_engine_pull_request(world, adapter, change, fork=False):
    world.pull_request("engine", 2, fill=change, fork=fork)
    world.pull_request("adapter", 1, body=depends_on("engine", 2))
    return world.ci(repository="adapter", event=world.event(1, "adapter"))


def head_of(world, number):
    return world.pull_requests.get("engine", number)["head"]["sha"]


def released_as_well(world, commit):
    """The release the engine's main has, held by another commit as well."""
    [release] = world.pull_requests.releases.values()
    world.pull_requests.releases["engine", f"build-{commit}"] = {**release, "tag_name": f"build-{commit}"}


def only_compatibility_json(engine):
    path = engine / "compatibility.json"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8", newline="")


def code(engine):
    (engine / "engine.py").write_text((engine / "engine.py").read_text(encoding="utf-8") + "\n", encoding="utf-8")


def a_setup(engine):
    path = engine / "compatibility.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["host"][1]["setup"] = [*document["host"][1]["setup"], "--features"]
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8", newline="")


def not_gzip():
    return b"vouched for, but no gzip"


def holding_a_link():
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:gz") as archive:
        member = tarfile.TarInfo("package/escape")
        member.type = tarfile.SYMTYPE
        member.linkname = "/etc/passwd"
        archive.addfile(member)
    return packed.getvalue()


def later_commit_on_main(world):
    tip = world.commit_on_main("engine", "later.txt")
    released_as_well(world, tip)


def behind(world, adapter):
    variables = named_engine_pull_request(world, adapter, code)
    world.commit_on_main("engine", "later.txt")
    return variables


def contained(world, adapter):
    variables = named_engine_pull_request(world, adapter, None)
    later_commit_on_main(world)
    return variables


def two_on_one_engine(world, adapter):
    world.pull_request("engine", 2, fill=code)
    world.pull_request("engine", 3, fill=lambda engine: (engine / "other.txt").write_text("x\n", encoding="utf-8"))
    both = depends_on("engine", 2) + depends_on("engine", 3).splitlines()[-1] + "\n"
    world.pull_request("adapter", 1, body=both)
    return world.ci(repository="adapter", event=world.event(1, "adapter"))


class Clock:
    def __init__(self, monkeypatch, on_sleep=None):
        self.now = 0.0
        self.slept = []
        self.on_sleep = on_sleep
        monkeypatch.setattr(releases, "monotonic", lambda: self.now)
        monkeypatch.setattr(releases, "sleep", self.sleep)

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds
        if self.on_sleep:
            self.on_sleep()


def withheld_release(world):
    """The engine's main has a release only once the test lets it be published."""
    [(key, release)] = world.pull_requests.releases.items()
    world.pull_requests.releases.clear()
    return key, release, key[1].removeprefix("build-")


def requests_failing(monkeypatch, where, error):
    reading = github.Api.get

    def get(api, path, timeout=None):
        if where in path:
            raise error
        return reading(api, path, timeout=timeout)

    monkeypatch.setattr(github.Api, "get", get)


class TestRunningAnAdapterOnEveryHostOfAnEngine:
    """Running an adapter on every host of an engine · host, mustPassWith

    A host is one way an engine is built and run, such as natively or under Node. A counterpart is run and judged on
    every host, and one host on which it does not hold fails the run.
    """

    class TestGivenAnAdaptersRun:
        """given an adapter's run"""

        def test_runs_every_host_of_the_engine_it_names(self, world):
            adapter = world.adapter_beside_engine(engine_document([], host=native_and_node(on_node="failed")))

            said = world.tool(adapter, 1)

            assert sorted(entry["holds"] for entry in entries(world)) == [False, True]
            [failing] = judged(world, said, "does not hold")
            assert "node" in failing

    class TestGivenAnAdapterFailingOnTheSecondHostOnly:
        def test_is_two_entries_and_two_table_rows_and_fails_the_run(self, world):
            """is two entries and two table rows, and fails the run"""
            engine, event = world.engine_under_test(host=native_and_node(on_node="failed"))

            said = world.tool(engine, 1, **world.ci(event=event))

            assert sorted(entry["holds"] for entry in entries(world)) == [False, True]
            [holding] = judged(world, said, "holds")
            [failing] = judged(world, said, "does not hold")
            assert "native" in holding and "node" not in holding
            assert "node" in failing and "native" not in failing
            rows = [row for row in world.table_rows() if row["repository"].startswith("[adapter]")]
            assert sorted((row["engine host"], row["result"].split(":")[0]) for row in rows) == [
                ("native", "✅ holds"),
                ("node", "❌ does not hold"),
            ]
            assert world.table_row("cascade-bridge-spec")["engine host"] == "—"


class TestRunningAnEnginesHostFromItsRelease:
    """Running an engine's host from its release · release, build-<commit>

    An adapter's run need not build the engine: where the engine's commit has a release whose bytes its notes vouch for,
    the host runs from that asset. Where the release does not serve, the host's setup runs instead.
    """

    class TestGivenAnEngineWithARelease:
        @pytest.mark.parametrize(
            "merging",
            [None, only_compatibility_json],
            ids=["at main", "a pull request changing only compatibility.json"],
        )
        def test_runs_each_host_from_the_release_running_no_setup(self, world, monkeypatch, tmp_path, merging):
            """runs each host from the release, running no setup"""
            adapter = released_engine(world, monkeypatch, tmp_path)
            variables = (
                named_engine_pull_request(world, adapter, merging) if merging else world.ci(repository="adapter")
            )

            said = world.tool(adapter, **variables)

            assert "  setup " not in said
            assert said.count("  release ") == 2
            assert [entry["holds"] for entry in entries(world)] == [True, True]

    class TestGivenAVouchedArchiveThatCannotBeUnpacked:
        @pytest.mark.parametrize(
            "packed",
            [not_gzip, holding_a_link],
            ids=["a file that is not gzip", "an archive holding a link the data filter refuses"],
        )
        def test_builds_the_host_by_its_setup(self, world, monkeypatch, tmp_path, packed):
            adapter = released_engine(world, monkeypatch, tmp_path, packed=packed())

            said = world.tool(adapter, 1, **world.ci(repository="adapter"))

            assert "could not be placed" in said
            assert f"  setup {sys.executable} -c raise SystemExit(1)" in said

    class TestGivenAReleaseBeingPublished:
        def test_is_waited_for_then_used(self, world, monkeypatch, tmp_path):
            """is waited for, then used"""
            adapter = released_engine(world, monkeypatch, tmp_path)
            key, release, commit = withheld_release(world)
            world.pull_requests.run("engine", commit)
            clock = Clock(monkeypatch, on_sleep=lambda: world.pull_requests.releases.update({key: release}))

            said = world.tool(adapter, **world.ci(repository="adapter"))

            assert clock.slept == [releases.POLL_SECONDS]
            assert "  setup " not in said
            assert said.count("  release ") == 2

    class TestGivenAReleaseThatNeverAppears:
        def test_is_given_six_minutes_each_request_to_github_cut_short_then_built(self, world, monkeypatch, tmp_path):
            """is given six minutes, each request to GitHub cut short at its time limit, then built"""
            adapter = released_engine(world, monkeypatch, tmp_path)
            _, _, commit = withheld_release(world)
            run = world.pull_requests.run("engine", commit)
            clock = Clock(monkeypatch)
            asked = []
            reading = github.Api.get

            def get(api, path, timeout=None):
                asked.append((path, timeout))
                return reading(api, path, timeout=timeout)

            monkeypatch.setattr(github.Api, "get", get)

            said = world.tool(adapter, 1, **world.ci(repository="adapter"))

            assert sum(clock.slept) == releases.WAIT_SECONDS
            assert max(clock.slept) == releases.POLL_SECONDS
            assert len([path for path, _ in asked if "releases/tags" in path]) == len(clock.slept) + 1
            assert f"waited 6 min for build-{commit}; {run['html_url']} had not finished" in said
            assert f"  setup {sys.executable} -c raise SystemExit(1)" in said
            polls = [timeout for path, timeout in asked if "actions/runs" in path]
            polls += [timeout for path, timeout in asked if "releases/tags" in path][1:]
            assert polls and None not in polls and max(polls) <= releases.POLL_TIMEOUT_SECONDS

    class TestGivenAForksPullRequest:
        """given a fork's pull request"""

        def test_is_refused_naming_it_before_anything_is_checked_out(self, world, monkeypatch, tmp_path):
            """is refused, naming it, before anything is checked out

            A fork's head is code the engine's repository did not push: it is never merged into a checkout that runs.
            """
            adapter = released_engine(world, monkeypatch, tmp_path)
            variables = named_engine_pull_request(world, adapter, code, fork=True)
            world.pull_requests.run("engine", head_of(world, 2))

            said = world.tool(adapter, 1, **variables)

            assert "the-cascade-protocol/engine/pull/2 is from a-fork-owner/engine" in said
            assert world.pull_requests.runs_read == []
            assert "  setup " not in said
