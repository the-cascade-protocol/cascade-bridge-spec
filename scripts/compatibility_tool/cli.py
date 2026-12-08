import argparse
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from compatibility_tool import bootstrap, github, judge, picking, placing, ready, runtimes
from compatibility_tool.console import Status, Stop, report
from compatibility_tool.document import FILE, counterparts, is_runtime, problems, read_file
from compatibility_tool.record import Record, Role

CHECKS = ("compatibility", "ready-to-merge")


@dataclass(frozen=True)
class Options:
    check: str
    mode: str
    results: Path
    spec_repository: str | None
    spec_picked: Path | None
    checkout_only: bool = False


def parse(usage, argv):
    parser = argparse.ArgumentParser(description=usage, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "directory",
        type=Path,
        nargs="?",
        default=Path("."),
        help="the repository under test; the current directory when omitted",
    )
    parser.add_argument("--check", choices=CHECKS, default=CHECKS[0])
    parser.add_argument("--results", default=None, help="where the record and the EARL reports go")
    parser.add_argument(
        "--spec-repository",
        default=os.environ.get("CASCADE_SPEC_REPOSITORY"),
        help="the cascade-bridge-spec the run picks a version of; the checkout this runs from, locally",
    )
    parser.add_argument("--spec-picked", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "--checkout-only",
        action="store_true",
        default=os.environ.get("CASCADE_CHECKOUT_ONLY") == "true",
        help="place the counterparts and record them, and run no check; for --check compatibility",
    )
    return parser.parse_args(argv)


def under_test(directory, options, event, partners):
    if options.mode == "local":
        return placing.locally(directory, "", Role.UNDER_TEST)
    return placing.on_disk(
        directory.name,
        github.url_on_this_server(event.repository),
        directory,
        Role.UNDER_TEST,
        placing.under_test_is(event, partners),
        bool(partners),
    )


def compatibility(directory, options, event, api, spec, partners):
    document = read_file(directory)
    refused = (
        [f"{directory} holds no {FILE}, which names what the compatibility check runs"]
        if document is None
        else problems(directory, document)
    )
    for problem in refused:
        report(False, problem)

    used = [under_test(directory, options, event, partners), spec]
    if refused:
        Record(directory, options.mode, used).save(options.results)
        return Status.FAIL

    if is_runtime(directory):
        used += runtimes.placed(directory, options, event, api)
    else:
        used += runtimes.named_by(directory, counterparts(document), options, event, api)
    record = Record(directory, options.mode, used)
    record.save(options.results)
    for entry in used:
        report(True, entry.describe())
    if options.checkout_only:
        return Status.OK

    shutil.rmtree(options.results / "earl", ignore_errors=True)
    runtimes.run(directory, record, options, api)
    status = judge.judge(record, options)
    record.save(options.results)
    judge.write_table(record, options)
    return status


def main(usage, argv=None):
    sys.stdout.reconfigure(line_buffering=True)  # a subprocess writes to this stdout too, and CI reads it in order
    args = parse(usage, argv)
    directory = args.directory.resolve()
    if not directory.is_dir():
        report(False, f"{directory} is not a directory")
        return Status.FAIL.exit_code
    if args.checkout_only and args.check != CHECKS[0]:
        report(False, f"--checkout-only places the counterparts of {CHECKS[0]}, not of {args.check}")
        return Status.FAIL.exit_code

    options = Options(
        check=args.check,
        mode="ci" if os.environ.get("CI") == "true" else "local",
        results=Path(args.results).resolve()
        if args.results
        else Path(tempfile.gettempdir()) / "cascade-compatibility" / directory.name,
        spec_repository=args.spec_repository,
        spec_picked=args.spec_picked,
        checkout_only=args.checkout_only,
    )
    options.results.mkdir(parents=True, exist_ok=True)
    github.take_token()
    api = github.Api()
    try:
        event = github.event(api) if options.mode == "ci" else github.Event("", None, "")
        reached = picking.follow(api, event, [], options.spec_repository) if options.mode == "ci" else []
        # Before the hop, so the version picked reads the tree that will land; merging again there changes nothing.
        partners = (
            placing.partners_merged(directory, event, reached)
            if options.mode == "ci" and args.check == CHECKS[0]
            else []
        )
        spec = bootstrap.picked(directory, options, event, reached, partners)
        hopped = bootstrap.hop(spec, directory, options)
        if hopped is not None:
            return hopped
        print(f"Repository: {directory}")
        print(f"Check:      {args.check} ({options.mode})")
        print()
        status = (
            ready.check(directory, options, event, api)
            if args.check == "ready-to-merge"
            else compatibility(directory, options, event, api, spec, partners)
        )
    except Stop as stop:
        report(False, str(stop))
        status = Status.FAIL
    print()
    print(f"{args.check}: {status.word}")
    print(status.verdict)
    return status.exit_code
