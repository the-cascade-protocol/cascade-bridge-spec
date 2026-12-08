#!/usr/bin/env python3
"""Usage:

    python3 scripts/compatibility.py <dir> [--check compatibility|ready-to-merge]
                                          [--results <dir>] [--spec-repository <url>]
                                          [--checkout-only]

compatibility: in a runtime, the repositories its cascade-runtime.json names, handed to its conformance command on
each host its compatibility.json names, and its report judged; in a repository a runtime reads, each runtime its
compatibility.json names, run so with the repository under test in place of the one of its name. ready-to-merge: the
merge gate. The version of every repository the run uses is picked when it runs; in a local run every sibling is
used as it is on disk. --checkout-only, or CASCADE_CHECKOUT_ONLY=true (compatibility): place and record the
counterparts, run nothing, exit 0.

Exit status is 1 when the check fails or did not run, 0 otherwise. Requires git; the compatibility check also needs
rdflib.
"""

import sys

from compatibility_tool.cli import main

if __name__ == "__main__":
    sys.exit(main(__doc__))
