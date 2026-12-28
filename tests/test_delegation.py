# Copyright (c) 2026 Fabian Stutzki
"""Verify the boundary between facade forwarding and explicit native handles."""

import copy

import pandas as pd
import pytest
from matplotlib.axes import _axes

from fast_fig import FFig, FigPresets
from fast_fig._colors import AXES_PLOT_METHODS
from fast_fig._style import AXES_STYLE_METHODS


def test_forwarding_prefers_axes_when_both_handles_have_the_method() -> None:
    """A shared native name stays bound to the selected axis, not the figure."""
    with FFig(ncols=2, isubplot=1, show=False) as fig:
        assert fig.get_facecolor == fig.ax.get_facecolor
        assert fig.get_facecolor != fig.figure.get_facecolor
        assert fig.get_size_inches == fig.figure.get_size_inches


def test_figure_presets_property_cannot_be_replaced() -> None:
    """A facade keeps its immutable source snapshot even after a replacement attempt."""
    config = FigPresets()
    with FFig(presets=config, show=False) as fig:
        with pytest.raises(AttributeError, match="presets"):
            fig.presets = FigPresets({"m": {"width": 18}})
        assert fig.presets is config


def test_lines_follow_the_latest_line_plot_of_the_selected_subplot() -> None:
    """Return a whole multi-column plot, skip other artists, and drop removed lines."""
    with FFig(ncols=2, show=False) as fig:
        assert fig.lines == []
        fig.plot([1, 2, 3])
        first, second = fig.plot(pd.DataFrame({"a": [1, 2], "b": [3, 4]}))
        fig.scatter([1, 2], [3, 4])
        assert fig.lines == [first, second]
        first.remove()
        assert fig.lines == [second]
        fig.next_axis()
        assert fig.lines == []


@pytest.mark.parametrize(("nrows", "ncols"), [(1, 1), (2, 1), (1, 2), (2, 2)])
def test_axes_match_subplot_indices_for_every_grid_shape(nrows: int, ncols: int) -> None:
    """Index the tuple exactly like set_current_axis(), excluding colorbar axes."""
    with FFig(nrows=nrows, ncols=ncols, show=False) as fig:
        fig.pcolor([[1, 2], [3, 4]])
        fig.colorbar()
        assert len(fig.axes) == nrows * ncols
        for index, axis in enumerate(fig.axes):
            fig.set_current_axis(index)
            assert fig.ax is axis
            assert fig.index == index


def test_shallow_copy_shares_the_native_figure() -> None:
    """Copying must not recurse while the copy has no handles yet."""
    with FFig(show=False) as fig:
        assert copy.copy(fig).figure is fig.figure
        with pytest.raises(AttributeError, match="no attribute"):
            _ = FFig.__new__(FFig).ax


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
