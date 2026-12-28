# Copyright (c) 2026 Fabian Stutzki
"""Verify export filename resolution without rendering a figure."""

from __future__ import annotations

from pathlib import Path

import pytest

from fast_fig import FFig
from fast_fig._export import export_paths, split_options

SUPPORTED = {"png", "pdf", "svg"}


@pytest.mark.parametrize(
    ("filename", "suffixes", "expected"),
    [
        ("plot.png", [], ["plot.png"]),
        ("plot.PNG", [".pdf"], ["plot.PNG", "plot.pdf"]),
        ("plot", [], ["plot.png"]),
        ("run_0.5", [], ["run_0.5.png"]),
        ("run_0.5", [".png", ".pdf"], ["run_0.5.png", "run_0.5.pdf"]),
        ("run_0.5.png", [".pdf"], ["run_0.5.png", "run_0.5.pdf"]),
        ("v1.2/plot.pdf", [".svg", ".pdf"], ["v1.2/plot.pdf", "v1.2/plot.svg"]),
    ],
)
def test_unsupported_endings_belong_to_the_name(
    filename: str, suffixes: list[str], expected: list[str]
) -> None:
    """Only a supported ending selects a format or is replaced by another one."""
    assert export_paths(Path(filename), suffixes, SUPPORTED) == [Path(name) for name in expected]


def test_explicit_encoding_keeps_a_custom_ending(tmp_path: Path) -> None:
    """An explicit format changes the encoding without changing the filename."""
    path = tmp_path / "plot.custom"
    with FFig(show=False) as fig:
        assert fig.save(path, format="png", dpi=40) == [path]
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_positional_options_use_the_last_dpi() -> None:
    """Formats and DPI values can be mixed in any order."""
    assert split_options([100, "pdf", 600, ".svg"]) == ([".pdf", ".svg"], 600)


@pytest.mark.parametrize("option", [True, 1.5, None])
def test_invalid_positional_options_are_rejected(option: object) -> None:
    """Booleans and floats are neither a DPI nor a format."""
    with pytest.raises(TypeError, match="integer DPI"):
        split_options([option])
