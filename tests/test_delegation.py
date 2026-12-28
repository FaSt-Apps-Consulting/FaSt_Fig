# Copyright (c) 2026 Fabian Stutzki
"""Verify the boundary between facade forwarding and explicit native handles."""

import copy

import numpy as np
import pytest
from matplotlib.axes import _axes

from fast_fig import FFig, FigPresets
from fast_fig._colors import AXES_PLOT_METHODS
from fast_fig._style import AXES_STYLE_METHODS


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


def test_every_native_drawing_method_is_classified() -> None:
    """A new Matplotlib method must be added to a list, or knowingly left native."""
    left_native = {"legend", "set"}  # FFig owns legend(); set() only changes properties.
    native = {
        name
        for name, member in vars(_axes.Axes).items()
        if callable(member) and not name.startswith(("_", "get_", "set_"))
    }
    assert native - AXES_PLOT_METHODS - AXES_STYLE_METHODS == left_native


def test_annotating_methods_use_the_figure_font() -> None:
    """Labels created from existing artists follow the figure's text defaults."""
    with FFig(fontsize=7, show=False) as fig:
        labels = fig.bar_label(fig.bar([1, 2], [3, 4]))
        assert [label.get_fontsize() for label in labels] == [7, 7]
