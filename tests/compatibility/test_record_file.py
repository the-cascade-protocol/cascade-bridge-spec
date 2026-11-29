from pathlib import Path

import pytest

from compatibility_tool.console import Stop
from compatibility_tool.record import Record


class TestTheRunRecordHandedToTheVersionARunPicked:
    """The run record handed to the version a run picked · compatibility_tool/record.py

    The version a caller fetched picks and places the repositories; the version picked runs the checks. The run record
    is what the first leaves for the second: each repository used, its commit and how it was picked.
    """

    class TestGivenAResultsDirectoryWithNoRunRecord:
        def test_says_the_run_wrote_none(self, tmp_path):
            with pytest.raises(Stop, match="no record"):
                Record.load(Path(tmp_path) / "elsewhere")
