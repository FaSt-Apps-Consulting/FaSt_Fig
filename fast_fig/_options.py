# Copyright (c) 2026 Fabian Stutzki
"""Typed keyword contracts for figure creation and watermark images."""

from __future__ import annotations

from math import inf
from numbers import Integral
from typing import TYPE_CHECKING, Literal, TypedDict

from ._preset_model import finite_number

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from matplotlib.colors import Colormap, Normalize

    from .fig_presets import FigPresets


class GridOptions(TypedDict, total=False):
    """Options shared by constructor and replacement grids."""

    isubplot: int
    sharex: bool | Literal["none", "all", "row", "col"]
    sharey: bool | Literal["none", "all", "row", "col"]
    wspace: float | None
    hspace: float | None


class _RuntimeOptions(GridOptions, total=False):
    """Constructor settings that do not override a template field."""

    show: bool
    block: bool
    presets: FigPresets | None
    colormap: str | None


class FigureOptions(_RuntimeOptions, total=False):
    """Optional constructor fields, including explicit template overrides."""

    width: float
    height: float
    fontfamily: str | Sequence[str]
    fontsize: float
    linewidth: float


def grid_integer(value: int, field: str) -> int:
    """Normalize native and NumPy integer dimensions/indices without accepting bools."""
    if not isinstance(value, Integral) or isinstance(value, bool):
        msg = f"{field} must be an integer, got {value!r}"
        raise TypeError(msg)
    return int(value)


def validate_grid_options(options: GridOptions, grid: tuple[int, int]) -> None:
    """Reject malformed dimensions, selection, sharing and spacing."""
    for field, value in zip(("nrows", "ncols"), grid, strict=True):
        if grid_integer(value, field) <= 0:
            msg = f"{field} must be positive, got {value!r}"
            raise ValueError(msg)
    grid_integer(options.get("isubplot", 0), "isubplot index")
    for field, value in (
        ("sharex", options.get("sharex", False)),
        ("sharey", options.get("sharey", False)),
    ):
        if not isinstance(value, (bool, str)):
            msg = f"{field} must be a boolean or a string, got {value!r}"
            raise TypeError(msg)
        if isinstance(value, str) and value not in ("none", "all", "row", "col"):
            msg = f"{field} must be one of 'none', 'all', 'row', 'col', got {value!r}"
            raise ValueError(msg)
    for field, value, count in (
        ("wspace", options.get("wspace"), grid[1]),
        ("hspace", options.get("hspace"), grid[0]),
    ):
        if value is not None:
            spacing = finite_number(value, field)
            if count > 1 and not 0 < count + (count - 1) * spacing < inf:
                msg = f"{field} leaves no positive subplot size: {value!r}"
                raise ValueError(msg)


def validate_figure_options(
    options: FigureOptions, grid: tuple[int, int], title: str | None
) -> None:
    """Reject invalid constructor arguments before allocating a pyplot figure."""
    unknown = options.keys() - FigureOptions.__optional_keys__
    if unknown:
        msg = f"Unexpected FFig options: {', '.join(sorted(unknown))}"
        raise TypeError(msg)
    validate_grid_options(options, grid)
    for field, value in (
        ("show", options.get("show", True)),
        ("block", options.get("block", False)),
    ):
        if not isinstance(value, bool):
            msg = f"{field} must be a boolean, got {value!r}"
            raise TypeError(msg)
    if title is not None and not isinstance(title, str):
        msg = f"title must be a string or None, got {title!r}"
        raise TypeError(msg)


def template_overrides(options: FigureOptions) -> Mapping[str, object]:
    """Extract only the constructor fields owned by the template schema."""
    return {
        key: value for key, value in options.items() if key not in _RuntimeOptions.__optional_keys__
    }


class WatermarkOptions(TypedDict, total=False):
    """Image options forwarded to Matplotlib's figure image."""

    cmap: str | Colormap | None
    norm: str | Normalize | None
    vmin: float | None
    vmax: float | None
    origin: Literal["upper", "lower"] | None
    resize: bool
    interpolation: str
    resample: bool
    filternorm: bool
    filterrad: float
    visible: bool
    rasterized: bool
    in_layout: bool
    clip_on: bool
    label: str
    gid: str
    url: str
