"""A runtime: the repositories its cascade-runtime.json names, each picked as a counterpart is, and its conformance
command run on each host with a folder for each. A repository under test that a runtime reads is handed in for the one
of its name."""

import json
from dataclasses import replace

from compatibility_tool import hosts, picking, placing
from compatibility_tool.console import Stop, report
from compatibility_tool.document import FILE, RUNTIME, is_runtime, name_clashes, named_repositories, read_file
from compatibility_tool.document import hosts as hosts_of
from compatibility_tool.github import Unreadable, repository_name, repository_path, url_on_this_server
from compatibility_tool.record import Role

PULL_REQUESTS = "CASCADE_PULL_REQUESTS"


def counterparts(directory):
    """Each repository as cascade-runtime.json writes it, the URL the run fetches it from, and the role it plays."""
    return [
        (
            written,
            url_on_this_server(repository_path(written)),
            Role.VOCABULARY if where == "vocabulary" else Role.ADAPTER,
        )
        for where, written in named_repositories(directory)
    ]


def place(directory, url, role, options, event, reached):
    if options.mode == "local":
        return placing.locally(directory, url, role)
    return placing.in_ci(url, reached, event, directory.parent / repository_name(url), role)


def placed(directory, options, event, api):
    """Each repository the runtime under test names."""
    listed = counterparts(directory)
    reached = (
        picking.follow(api, event, [url for _, url, _ in listed], options.spec_repository)
        if options.mode == "ci"
        else []
    )
    rows = [place(directory, url, role, options, event, reached) for _, url, role in listed]
    return [*rows, *placing.not_used(reached)]


def named_by(directory, listed, options, event, api):
    """Each runtime the repository under test names, and each repository one of them names but the one under test."""
    reached = picking.follow(api, event, listed, options.spec_repository) if options.mode == "ci" else []
    rows = []
    for url in listed:
        row = place(directory, url, Role.CONFORMANCE, options, event, reached)
        if not is_runtime(row.path):
            raise Stop(f"{url} holds no {RUNTIME}, and {FILE} names runtimes alone")
        rows.append(row)
    read = {}
    for row in rows:
        for _, url, role in counterparts(row.path):
            if repository_name(url).casefold() != directory.name.casefold():
                read.setdefault(url, role)
    clashes = name_clashes(directory, [*listed, *read], f"{FILE} and the {RUNTIME} of each runtime it names")
    if clashes:
        raise Stop("; ".join(clashes))
    if options.mode == "ci":
        reached = picking.follow(api, event, [*listed, *read], options.spec_repository)
    rows += [place(directory, url, role, options, event, reached) for url, role in read.items()]
    return [*rows, *placing.not_used(reached)]


def folders(runtime, paths):
    """--folder <repository>=<folder> for each repository, keyed as cascade-runtime.json writes it."""
    return [
        argument for written, url, _ in counterparts(runtime) for argument in ("--folder", f"{written}={paths[url]}")
    ]


def side(pull, name):
    found = pull.get(name) or {}
    return {
        "ref": found.get("ref"),
        "sha": found.get("sha"),
        "repo": {"full_name": (found.get("repo") or {}).get("full_name")},
    }


def pull_requests(api, into):
    """Every pull request the run read, as it read them with its token, keyed owner/repository/pull/N: null where it
    could not. A runtime picks what it reads from no checkout by them, as an adapter's build, with no token of its own."""
    read = {
        named.label: None
        if isinstance(pull, Unreadable)
        else {
            "body": pull.get("body"),
            "state": pull.get("state"),
            "merged": pull.get("merged"),
            "base": side(pull, "base"),
            "head": side(pull, "head"),
        }
        for named, pull in api.pulls.items()
    }
    into.write_text(json.dumps(read, indent=2), encoding="utf-8")
    return into


def run(directory, record, options, api):
    """Each host of each runtime the run checks, its conformance command run: a row of its own per host."""
    print("The runtime's conformance command on each host")
    handed = {PULL_REQUESTS: str(pull_requests(api, options.results / "pull-requests.json"))}
    reports = options.results / "earl"
    reports.mkdir(parents=True, exist_ok=True)
    paths = {entry.repository: entry.path for entry in record.used if entry.role in (Role.VOCABULARY, Role.ADAPTER)}
    if is_runtime(directory):
        under_test = next(entry for entry in record.used if entry.role is Role.UNDER_TEST)
        record.used.append(replace(under_test, how="its conformance command", role=Role.CONFORMANCE, path=directory))
    set_up = {}
    index = 0
    for runtime in record.conformance:
        under_test = (
            {}
            if is_runtime(directory)
            else {
                url: directory
                for _, url, _ in counterparts(runtime.path)
                if repository_name(url).casefold() == directory.name.casefold()
            }
        )
        if not under_test and not is_runtime(directory):
            raise Stop(
                f"{runtime.path.name} does not name {directory.name} in {RUNTIME}, so its conformance command would run "
                f"without what is under test"
            )
        folders_handed = folders(runtime.path, {**paths, **under_test})
        listed = hosts_of(read_file(runtime.path))
        problem = hosts.unrunnable(listed)
        if problem:
            report(False, f"{runtime.path} {problem}, so its conformance command was not run")
            continue
        for row, host in zip(record.on_each_host(runtime, [host["name"] for host in listed]), listed, strict=True):
            index += 1
            run_on_host(row, host, folders_handed, set_up, reports / f"conformance-on-host-{index}.ttl", handed)


def run_on_host(row, host, handed, set_up, earl, env=None):
    command = hosts.prepared(row.path, row.host, host, set_up)
    if command is None:
        return
    argv = [*command, "--report", str(earl), *handed]
    print(f"  run   {' '.join(argv)}   (in {row.path}, on {row.host})")
    status = hosts.execute(argv, row.path, env)
    if status is None:
        return
    row.report = earl
    wrote = f"its report is {earl}" if earl.is_file() else "it wrote no report"
    report(True, f"the conformance command ran on {row.host}, exit status {status}, which nothing relies on; {wrote}")
