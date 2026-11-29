# Copyright (c) 2026 Fabian Stutzki
"""Verify artist and colorbar state when clearing and reusing figures."""

from __future__ import annotations

import gc
from typing import Literal, assert_never
from weakref import ref

import pytest
from matplotlib.colors import to_rgba

from fast_fig import FFig

SHOW = False


@pytest.mark.parametrize(
    ("operation", "expected_axes"), [("clear", 1), ("clf", 1), ("cla", 1), ("subplot", 2)]
)
@pytest.mark.parametrize("remove_colorbar", [False, True], ids=["attached-bar", "removed-bar"])
def test_clearing_discards_stale_handles_and_colorbar(
    operation: Literal["clear", "clf", "cla", "subplot"],
    expected_axes: int,
    *,
    remove_colorbar: bool,
) -> None:
    """Cleared artist handles cannot supply a colorbar, and a new surface can."""
    with FFig(show=SHOW) as fig:
        fig.plot([1, 2])
        fig.bar_plot([1, 2], [3, 4])
        fig.pcolor([[1, 2], [3, 4]])
        colorbar = fig.colorbar()
        if remove_colorbar:
            colorbar.remove()

        match operation:
            case "subplot":
                fig.subplot(1, 2)
            case "clear" | "clf" | "cla":
                getattr(fig, operation)()
            case unreachable:
                assert_never(unreachable)

        assert fig.handle_plot is None
        assert fig.handle_bar is None
        assert fig.handle_surface is None
        assert len(fig.handle_fig.axes) == expected_axes
        with pytest.raises(ValueError, match="live mappable"):
            fig.colorbar()
        surface = fig.pcolor([[10, 20], [30, 40]])
        assert fig.colorbar().mappable is surface


def test_cla_preserves_other_subplot_data_handles_and_cycle() -> None:
    """Clearing one axis preserves the other axis's artists, handles, and cycle position."""
    with FFig(ncols=2, show=SHOW) as fig:
        fig.set_cycle({"red": "red", "blue": "blue"}, ["red", "blue"], ["-"])
        fig.plot([1, 2])
        fig.pcolor([[1, 2], [3, 4]])
        cleared_colorbar = fig.colorbar()
        first_axis = fig.current_axis
        fig.subplot(1)
        lines = fig.plot([3, 4])
        bars = fig.bar_plot([1, 2], [3, 4])
        surface = fig.pcolor([[1, 2], [3, 4]])
        kept_colorbar = fig.colorbar()
        second_axis = fig.current_axis
        fig.subplot(0)

        assert fig.cla() is None

        assert fig.current_axis is first_axis
        assert cleared_colorbar.ax not in fig.handle_fig.axes
        assert kept_colorbar.ax in fig.handle_fig.axes
        assert lines[0] in second_axis.lines
        assert fig.handle_plot is lines
        assert fig.handle_bar is bars
        assert fig.handle_surface is surface
        assert to_rgba(fig.plot([5, 6])[0].get_color()) == to_rgba("red")
        with pytest.raises(ValueError, match="live mappable"):
            fig.colorbar()
        fig.subplot(1)
        assert to_rgba(fig.plot([7, 8])[0].get_color()) == to_rgba("blue")
        assert fig.colorbar().mappable is surface


@pytest.mark.parametrize("state", ["empty", "removed", "other_subplot", "raw_figure_clear"])
def test_colorbar_rejects_missing_or_detached_surfaces(
    state: Literal["empty", "removed", "other_subplot", "raw_figure_clear"],
) -> None:
    """A colorbar never borrows missing, removed, or foreign-subplot data."""
    with FFig(ncols=2, show=SHOW) as fig:
        match state:
            case "empty":
                pass
            case "removed":
                fig.pcolor([[1, 2], [3, 4]]).remove()
            case "other_subplot":
                fig.pcolor([[1, 2], [3, 4]])
                fig.subplot(1)
            case "raw_figure_clear":
                fig.pcolor([[1, 2], [3, 4]])
                fig.handle_fig.clear()
            case unreachable:
                assert_never(unreachable)

        axes = fig.handle_fig.axes
        with pytest.raises(ValueError, match="live mappable"):
            fig.colorbar()
        assert fig.handle_fig.axes == axes


def test_cla_preserves_caller_managed_colorbar_axes() -> None:
    """An explicit colorbar axes remains part of the caller's configured grid."""
    with FFig(ncols=2, show=SHOW) as fig:
        fig.pcolor([[1, 2], [3, 4]])
        cax = fig.handle_fig.axes[1]
        colorbar = fig.colorbar(cax)

        fig.cla()

        assert colorbar.ax is cax
        assert cax in fig.handle_fig.axes
        assert fig.plot([1, 2])[0].axes in fig.handle_fig.axes


def test_removed_colorbar_can_be_collected_before_axis_clear() -> None:
    """Bookkeeping does not keep an explicitly removed colorbar and its data alive."""
    with FFig(show=SHOW) as fig:
        fig.pcolor([[1, 2], [3, 4]])
        colorbar = fig.colorbar()
        reference = ref(colorbar)
        colorbar.remove()
        del colorbar

        gc.collect()

        assert reference() is None
        fig.cla()
        assert fig.plot([1, 2])[0].axes in fig.handle_fig.axes


def test_cla_removes_automatic_colorbar_after_its_mappable_is_removed() -> None:
    """A detached source must not prevent FFig from clearing its subplot."""
    with FFig(show=SHOW) as fig:
        image = fig.imshow([[1, 2], [3, 4]])
        colorbar = fig.colorbar(use_gridspec=False)
        image.remove()

        fig.cla()

        assert fig.handle_fig.axes == [fig.current_axis]
        assert colorbar.ax not in fig.handle_fig.axes
        assert image.colorbar is None
