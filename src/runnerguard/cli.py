"""Command-line entrypoint stub for RunnerGuard."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from runnerguard import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="runnerguard",
        description="Local-first CLI security auditor for GitLab Runner Docker Executor.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"runnerguard {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("version", help="Show RunnerGuard version.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the RunnerGuard CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "version":
        print(f"runnerguard {__version__}")
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
