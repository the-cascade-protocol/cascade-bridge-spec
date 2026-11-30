import subprocess

from compatibility_tool import packages
from compatibility_tool.console import Status, report
from compatibility_tool.document import CRATE, FILE, is_adapter, is_vocabulary, kind


def lint_adapter(directory, spec):
    argv = [
        packages.validator(),
        "validate",
        str(directory),
        "--extra-profiles-path",
        str(spec / "adapter"),
        "--profile-identifier",
        "cascade-bridge-adapter",
        "--no-paging",
        "--verbose",
    ]
    print(f"  run   {' '.join(argv)}")
    return subprocess.run(argv).returncode == 0


def validate(directory, document, spec):
    print(f"{FILE} and, in an adapter, the crate")
    if is_adapter(directory) and not lint_adapter(directory, spec.path):
        report(False, f"{directory} does not pass the Cascade Bridge Adapter profile")
        return Status.FAIL
    if document is None:
        if is_adapter(directory):
            return Status.OK
        if is_vocabulary(directory):
            report(
                False,
                f"{directory} holds a {CRATE} whose root is no bridge:Adapter, so it is a vocabulary, and a vocabulary states {FILE}",
            )
            return Status.FAIL
        report(False, f"{directory} holds no {CRATE}, so it is {kind(directory)}, and {kind(directory)} states {FILE}")
        return Status.FAIL
    return Status.OK
