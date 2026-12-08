"""A host of a runtime, as its compatibility.json states it: a setup run once, then a command."""

import os
import shutil
import subprocess
from pathlib import Path

from compatibility_tool.console import report


def executable(argv, cwd):
    first = argv[0]
    if "/" in first or "\\" in first:
        candidate = Path(cwd, first)
        return [str(candidate) if candidate.exists() else first, *argv[1:]]
    return [shutil.which(first) or first, *argv[1:]]  # so Windows finds npm.cmd


def execute(argv, cwd, env=None):
    try:
        run = subprocess.run(
            executable(argv, cwd),
            cwd=cwd,
            env=None if env is None else {**os.environ, **env},
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        report(False, f"{argv[0]} could not be started in {cwd}: {error}")
        return None
    for line in (run.stdout + run.stderr).splitlines():
        print(f"        | {line}")
    return run.returncode


def vectors(host):
    setup, command = host.get("setup"), host.get("command")
    if isinstance(setup, list) and setup and isinstance(command, list) and command:
        return setup, command
    return None


def unrunnable(listed):
    names = [host.get("name") if isinstance(host, dict) else None for host in listed]
    if not names:
        return "names no host"
    if not all(isinstance(name, str) for name in names):
        return "lists a host with no name"
    repeated = sorted({name for name in names if names.count(name) > 1})
    return f"names more than one host {', '.join(repeated)}" if repeated else None


def prepared(runtime, name, host, set_up):
    """The host's command once its setup has run in the runtime, which happens once a run; None where it cannot run."""
    found = vectors(host)
    if found is None:
        report(False, f"{runtime} states no setup and command for {name}, so the conformance command was not run on it")
        return None
    setup, command = found
    if (runtime, name) not in set_up:
        print(f"  setup {' '.join(setup)}   (in {runtime}, for {name})")
        set_up[runtime, name] = command if execute(setup, runtime) == 0 else None
        if set_up[runtime, name] is None:
            report(False, f"the setup for {name} failed in {runtime}")
    if set_up[runtime, name] is None:
        report(False, f"the conformance command was not run on {name}: its setup failed")
    return set_up[runtime, name]
