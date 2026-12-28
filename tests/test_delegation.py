# Copyright (c) 2026 Fabian Stutzki
"""Verify the boundary between facade forwarding and explicit native handles."""

import copy

import numpy as np
import pytest

from fast_fig import FFig, FigPresets


def test_forwarding_prefers_axes_when_both_handles_have_the_method() -> None:
    """A shared native name stays bound to the selected axis, not the figure."""
    with FFig(ncols=2, isubplot=1, show=False) as fig:
        assert fig.get_facecolor == fig.current_axis.get_facecolor
        assert fig.get_facecolor != fig.handle_fig.get_facecolor
        assert fig.get_size_inches == fig.handle_fig.get_size_inches


def test_figure_presets_property_cannot_be_replaced() -> None:
    """A facade keeps its immutable source snapshot even after a replacement attempt."""
    config = FigPresets()
    with FFig(presets=config, show=False) as fig:
        with pytest.raises(AttributeError, match="presets"):
            fig.presets = FigPresets({"m": {"width": 18}})
        assert fig.presets is config


def test_line_list_operations_require_explicit_handle() -> None:
    """Expose list operations on the line handle, not the facade."""
    with FFig(show=False) as fig:
        (line,) = fig.plot([1, 2, 3])
        lines = fig.handle_plot
        assert lines is not None
        assert lines.count(line) == 1
        assert not hasattr(fig, "count")


@pytest.mark.parametrize(("nrows", "ncols", "shape"), [(2, 1, (2,)), (1, 2, (2,)), (2, 2, (2, 2))])
def test_array_operations_require_explicit_grid(
    nrows: int, ncols: int, shape: tuple[int, ...]
) -> None:
    """Keep NumPy's squeezed shapes and row-major order on the explicit handle."""
    with FFig(nrows=nrows, ncols=ncols, show=False) as fig:
        grid = fig.handle_axis
        assert isinstance(grid, np.ndarray)
        assert grid.shape == shape
        assert list(grid.reshape(-1)) == fig.handle_fig.axes
        assert not hasattr(fig, "reshape")


def test_shallow_copy_shares_the_native_figure() -> None:
    """Copying must not recurse while the copy has no handles yet."""
    with FFig(show=False) as fig:
        assert copy.copy(fig).handle_fig is fig.handle_fig
        with pytest.raises(AttributeError, match="no attribute"):
            _ = FFig.__new__(FFig).current_axis
