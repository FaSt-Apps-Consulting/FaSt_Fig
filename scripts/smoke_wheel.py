# Copyright (c) 2026 Fabian Stutzki
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
# Install the wheel in /tmp/wheel-smoke, then run with python -I.
"""Smoke-test the installed fast_fig wheel without the project environment."""

from __future__ import annotations

import re
import struct
import sys
from importlib.metadata import distribution
from importlib.resources import files
from pathlib import Path
from site import getsitepackages
from tempfile import TemporaryDirectory
from typing import Final

import matplotlib as mpl
import matplotlib.pyplot as plt

import fast_fig

EXPECTED_DEPENDENCIES: Final = frozenset({"matplotlib", "numpy", "pandas", "pyyaml"})
SIZE_INCHES: Final = (4, 3)
DEFAULT_DPI: Final = 300


class SmokeCheckError(RuntimeError):
    """An installed-wheel smoke check failed."""


def _check(detail: str, *, condition: bool) -> None:
    """Keep checks active even when Python assertions are disabled."""
    if not condition:
        raise SmokeCheckError(detail)


def _check_installation() -> None:
    """Check import provenance, distribution metadata, and the typing marker."""
    _check("Run the wheel smoke check with python -I", condition=bool(sys.flags.isolated))
    checkout = Path(__file__).resolve().parents[1]
    prefix = Path(sys.prefix).resolve()
    module_file = fast_fig.__file__
    if module_file is None:
        detail = "fast_fig imported without a module file"
        raise SmokeCheckError(detail)
    origin = Path(module_file).resolve()
    site_packages = tuple(Path(directory).resolve() for directory in getsitepackages())
    _check(
        f"fast_fig resolved to {origin}, not installed site-packages under {prefix}",
        condition=origin.is_relative_to(prefix)
        and not origin.is_relative_to(checkout)
        and any(origin.is_relative_to(directory) for directory in site_packages),
    )

    dist = distribution("fast_fig")
    _check(
        f"Installed fast_fig distribution does not own {origin}",
        condition=any(Path(entry.locate()).resolve() == origin for entry in dist.files or ()),
    )
    _check(
        "Missing fast_fig distribution version",
        condition=bool(dist.metadata.get("Version", "").strip()),
    )
    declared = {
        re.sub(r"[-_.]+", "-", name).lower()
        for requirement in dist.requires or ()
        for name in re.findall(r"^[A-Za-z0-9][A-Za-z0-9._-]*", requirement)
    }
    _check(
        f"Expected dependencies {sorted(EXPECTED_DEPENDENCIES)}, got {sorted(declared)}",
        condition=declared == EXPECTED_DEPENDENCIES,
    )
    _check(
        f"Missing py.typed next to {origin}",
        condition=files(fast_fig).joinpath("py.typed").is_file(),
    )


def _check_rendering() -> None:
    """Exercise the public drawing, export, and context-manager APIs."""
    mpl.use("Agg")
    mpl.rcdefaults()
    with TemporaryDirectory() as temp_dir:
        png = Path(temp_dir) / "smoke.png"
        expected = [png, png.with_suffix(".pdf"), png.with_suffix(".svg")]
        preset_file = Path(temp_dir) / "presets.json"
        preset_file.write_text('{"m": {"width": 10.16, "height": 7.62}}', encoding="utf-8")
        presets = fast_fig.FigPresets.from_json(preset_file)
        with fast_fig.FFig(show=False, presets=presets) as fig:
            figure_number = fig.handle_fig.number
            _check("Figure was not registered", condition=plt.fignum_exists(figure_number))
            fig.plot([[0, 0, 2], [1, 2, 1], [2, 1, 0]])
            surface = fig.pcolor([[0, 1], [2, 3]])
            colorbar = fig.colorbar(label="Value")
            expected_line_count = 2
            _check(
                "Expected two plotted lines",
                condition=len(fig.current_axis.lines) == expected_line_count,
            )
            _check(
                "Surface was not attached to the axes",
                condition=surface in fig.current_axis.collections,
            )
            _check(
                "Expected an attached colorbar for the surface",
                condition=colorbar.mappable is surface and colorbar.ax in fig.handle_fig.axes,
            )
            size = tuple(fig.handle_fig.get_size_inches())
            _check(f"Expected {SIZE_INCHES} in, got {size}", condition=size == SIZE_INCHES)
            exported = fig.save(png, "pdf", ".svg", "png", ".pdf")
            _check(f"Expected {expected}, exported {exported}", condition=exported == expected)

        _check(
            f"Figure {figure_number} was not closed", condition=not plt.fignum_exists(figure_number)
        )
        for path in expected:
            _check(
                f"Missing or empty export: {path}",
                condition=path.is_file() and path.stat().st_size > 0,
            )

        # The first PNG chunk (IHDR) holds the raster width and height.
        header = struct.Struct(">8s4x4sII")
        with png.open("rb") as stream:
            signature, chunk, width, height = header.unpack(stream.read(header.size))
        _check(
            f"Invalid PNG header: {png}",
            condition=signature == b"\x89PNG\r\n\x1a\n" and chunk == b"IHDR",
        )
        pixels = tuple(inches * DEFAULT_DPI for inches in SIZE_INCHES)
        _check(
            f"Expected {pixels} px at {DEFAULT_DPI} dpi, got {(width, height)}",
            condition=(width, height) == pixels,
        )


def main() -> None:
    """Run all smoke checks, preserving original tracebacks on failure."""
    _check_installation()
    _check_rendering()


if __name__ == "__main__":
    main()
