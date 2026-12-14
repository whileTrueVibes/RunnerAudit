"""Smoke tests for the RunnerGuard package and CLI entrypoint stub."""

from __future__ import annotations

import pytest

from runnerguard import __version__
from runnerguard.cli import main


def test_version_constant() -> None:
    """Package exposes the expected initial semantic version."""
    assert __version__ == "0.1.0"


def test_version_subcommand(capsys: pytest.CaptureFixture[str]) -> None:
    """The `version` subcommand prints the version and exits cleanly."""
    exit_code = main(["version"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert f"runnerguard {__version__}" in captured.out


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    """The `--version` flag prints the version and exits with code 0."""
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    captured = capsys.readouterr()
    assert exc_info.value.code == 0
    assert f"runnerguard {__version__}" in captured.out
