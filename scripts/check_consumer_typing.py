# Copyright (c) 2026 Fabian Stutzki
# /// script
# requires-python = ">=3.12"
# dependencies = ["ty==0.0.112"]
# ///
# How to run from outside the checkout, with a wheel and ty installed together:
# /path/to/consumer/bin/python -I /path/to/checkout/scripts/check_consumer_typing.py
# From the source checkout: uv run --no-sync python scripts/check_consumer_typing.py --source
"""Check the same positive and negative consumer files against source or an installed wheel."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from importlib.metadata import distribution, version
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Sequence

CHECKER_VERSION: Final = "0.0.112"
CHECKOUT: Final = Path(__file__).resolve().parents[1]
CASES: Final = Path(__file__).resolve().with_name("typing_cases")


class ProbeError(RuntimeError):
    """The consumer environment or a typing case failed its contract."""


def _wheel_origin() -> Path:
    """Reject checkout imports, editable installs, and missing package files."""
    if not sys.flags.isolated or Path.cwd().is_relative_to(CHECKOUT):
        msg = "Use python -I from outside the checkout in the wheel consumer environment"
        raise ProbeError(msg)
    spec = find_spec("fast_fig")
    if spec is None or spec.origin is None:
        msg = "fast_fig is not installed in the consumer environment"
        raise ProbeError(msg)
    origin = Path(spec.origin).resolve()
    installed_files = distribution("fast_fig").files or ()
    if (
        origin.is_relative_to(CHECKOUT)
        or not origin.is_relative_to(Path(sys.prefix).resolve())
        or not any(Path(entry.locate()).resolve() == origin for entry in installed_files)
        or not origin.with_name("py.typed").is_file()
    ):
        msg = f"Expected a typed wheel installation in the consumer environment, got {origin}"
        raise ProbeError(msg)
    return origin


def _check_case(case: Path, workspace: Path, search_paths: Sequence[Path]) -> None:
    """Match exact diagnostic rules and lines; unrelated failures must fail the probe."""
    probe = workspace / case.name
    shutil.copyfile(case, probe)
    expected = sorted(
        (line_number, rule)
        for line_number, line in enumerate(case.read_text(encoding="utf-8").splitlines(), 1)
        for rule in re.findall(r"# expect: ([\w-]+)$", line)
    )
    command = [
        sys.executable,
        "-I",
        "-m",
        "ty",
        "check",
        "--python",
        sys.executable,
        "--output-format",
        "concise",
        "--color",
        "never",
        "--no-progress",
        "--error-on-warning",
        *(arg for path in search_paths for arg in ("--extra-search-path", str(path))),
        probe.name,
    ]
    result = subprocess.run(  # noqa: S603 - invoke the current interpreter and pinned ty
        command, cwd=workspace, capture_output=True, text=True, timeout=120, check=False
    )
    actual = sorted(
        (int(line), rule)
        for line, rule in re.findall(
            rf"^{re.escape(probe.name)}:(\d+):\d+: (?:error|warning)\[([\w-]+)\]",
            result.stdout,
            flags=re.MULTILINE,
        )
    )
    sys.stdout.write(f"{probe.name}: ty exit {result.returncode}\n{result.stdout}{result.stderr}")
    if result.returncode != bool(expected) or actual != expected:
        msg = f"{probe.name}: expected diagnostics {expected}, got {actual}"
        raise ProbeError(msg)


def main() -> None:
    """Run shared typing cases in a temporary project outside the checkout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="store_true", help="check the checkout source")
    arguments = parser.parse_args()
    installed_version = version("ty")
    if installed_version != CHECKER_VERSION:
        msg = f"Expected ty {CHECKER_VERSION}, got {installed_version}"
        raise ProbeError(msg)
    search_paths = [CHECKOUT] if arguments.source else []
    origin = CHECKOUT / "fast_fig" if arguments.source else _wheel_origin()
    sys.stdout.write(f"ty {installed_version}; fast_fig: {origin}\n")
    with TemporaryDirectory(prefix="fast-fig-typing-") as directory:
        workspace = Path(directory)
        for case in sorted(CASES.glob("[!_]*.py")):
            _check_case(case, workspace, search_paths)


if __name__ == "__main__":
    main()
