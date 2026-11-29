# Copyright (c) 2026 Fabian Stutzki
"""Release command failures must stop verification before later stages."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "failure",
    [
        ("lint", "sync"),
        ("locked", "sync"),
        ("minimum", "sync"),
        ("latest", "sync"),
        ("locked", "types"),
        ("minimum", "types"),
        ("latest", "types"),
        ("locked", "tests"),
        ("minimum", "tests"),
        ("latest", "tests"),
    ],
)
def test_verification_propagates_runner_failure(
    failure: tuple[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An early tool failure cannot turn into a successful verification result."""
    profile, stage = failure
    bash = shutil.which("bash")
    assert bash is not None
    uv = tmp_path / "uv"
    uv.write_text(
        "#!/usr/bin/env bash\n"
        'case "$FAIL_ON:$*" in\n'
        '  sync:sync*|types:*" ty check "*|tests:*" pytest"*) exit 73 ;;\n'
        "esac\n"
        "exit 0\n",
        encoding="utf-8",
    )
    uv.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAIL_ON", stage)

    result = subprocess.run(  # noqa: S603 - fixed local verification command
        [bash, str(ROOT / "scripts/check.sh"), profile],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 73, f"{profile}/{stage}: {result.stdout}{result.stderr}"


@pytest.mark.parametrize(
    "names",
    [[], ["only.whl"], ["only.tar.gz"], ["first.whl", "second.whl", "source.tar.gz"]],
)
def test_artifact_validation_rejects_missing_or_ambiguous_distributions(
    names: list[str], tmp_path: Path
) -> None:
    """Artifact selection must not silently pick an arbitrary wheel."""
    bash = shutil.which("bash")
    assert bash is not None
    for name in names:
        (tmp_path / name).touch()

    result = subprocess.run(  # noqa: S603 - fixed local artifact validation command
        [bash, str(ROOT / "scripts/check-wheel.sh"), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2, result.stdout + result.stderr
