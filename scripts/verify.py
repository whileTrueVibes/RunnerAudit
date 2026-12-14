"""Unified local and CI verification script for RunnerGuard."""

from __future__ import annotations

import subprocess
import sys

CHECKS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Ruff lint", (sys.executable, "-m", "ruff", "check", ".")),
    ("Ruff format check", (sys.executable, "-m", "ruff", "format", "--check", ".")),
    ("Mypy strict typecheck", (sys.executable, "-m", "mypy", "src", "tests", "scripts")),
    ("Pytest suite", (sys.executable, "-m", "pytest")),
)


def main() -> int:
    """Run all quality gates in order and stop on the first failure."""
    for label, command in CHECKS:
        print(f"==> {label}")
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            print(f"FAILED: {label} (exit code {result.returncode})", file=sys.stderr)
            return result.returncode
    print("verify: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
