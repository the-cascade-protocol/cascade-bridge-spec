"""What the compatibility check reads a report with, installed once the version is picked."""

import os
import subprocess
import sys

from compatibility_tool.bootstrap import SPEC_ROOT
from compatibility_tool.console import Stop

BY_HAND = "python3 -m pip install --group <cascade-bridge-spec>/pyproject.toml:tool"


def install():
    if os.environ.get("CI") != "true":
        return
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--quiet",
            "--disable-pip-version-check",
            "--no-compile",
            "--group",
            f"{SPEC_ROOT / 'pyproject.toml'}:tool",
        ],
        check=False,
    )


def installed(name):
    try:
        return __import__(name)
    except ImportError:
        install()
    try:
        return __import__(name)
    except ImportError as error:
        raise Stop(f"{name} is not installed, and the check reads a report with it: {BY_HAND}") from error
