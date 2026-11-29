# Copyright (c) 2026 Fabian Stutzki
"""Typed keyword contracts for figure creation and watermark images."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, TypedDict

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    import numpy.typing as npt
    from matplotlib.colors import Colormap, Normalize


class FigureOptions(TypedDict, total=False):
    """Optional constructor fields, with each value's actual native type."""

    isubplot: int
    sharex: bool | Literal["none", "all", "row", "col"]
    sharey: bool | Literal["none", "all", "row", "col"]
    show: bool
    wspace: float | None
    hspace: float | None
    presets: dict[str, npt.ArrayLike | dict[str, npt.ArrayLike]] | str | Path | None
    width: float
    height: float
    fontfamily: str | Sequence[str]
    fontsize: float
    linewidth: float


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
