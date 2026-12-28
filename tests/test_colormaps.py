# Copyright (c) 2026 Fabian Stutzki
"""Verify the default colormap shared by all color-mapped plots."""

from __future__ import annotations

import matplotlib as mpl
import pytest

from fast_fig import FFig, FigPresets

DATA = [[1, 2, 3], [2, 4, 1], [3, 1, 2]]
CALLS = {
    "pcolor": (DATA,),
    "pcolor_log": (DATA,),
    "pcolor_square": (DATA,),
    "pcolormesh": (DATA,),
    "imshow": (DATA,),
    "contour": (DATA,),
    "contourf": (DATA,),
    "hexbin": ([1, 2], [1, 2]),
}


@pytest.mark.parametrize("method", CALLS)
def test_plots_share_the_configured_colormap(method: str) -> None:
    """Built-in, preset, constructor, and call values take precedence in that order."""
    presets = FigPresets({"colormap": "magma"})
    for options, expected in (
        ({}, "nipy_spectral"),
        ({"presets": presets}, "magma"),
        ({"presets": presets, "colormap": "cividis"}, "cividis"),
    ):
        with FFig(show=False, **options) as fig:
            assert getattr(fig, method)(*CALLS[method]).get_cmap().name == expected
            assert getattr(fig, method)(*CALLS[method], cmap="gray").get_cmap().name == "gray"


def test_scatter_uses_the_configured_colormap_without_global_changes() -> None:
    """The default belongs to the figure, not to Matplotlib."""
    before = mpl.rcParams["image.cmap"]
    with FFig(colormap="cividis", show=False) as fig:
        assert fig.scatter([1, 2], [1, 2], c=[1, 2]).get_cmap().name == "cividis"
        assert mpl.rcParams["image.cmap"] == before


@pytest.mark.parametrize(("value", "error"), [("no_such_map", ValueError), (3, TypeError)])
def test_invalid_colormaps_are_rejected(value: object, error: type[Exception]) -> None:
    """Report invalid names while loading, before a figure exists."""
    with pytest.raises(error, match="colormap"):
        FigPresets({"colormap": value})
    with pytest.raises(error, match="colormap"):
        FFig(colormap=value, show=False)
