# Copyright (c) 2026 Fabian Stutzki
"""Verify subplot ownership and primary dataset colors."""

from __future__ import annotations

import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.colors import to_rgba, to_rgba_array

from fast_fig import FFig


def test_empty_and_cleared_subplot_has_no_dataset_color() -> None:
    """An empty subplot cannot borrow another subplot's color."""
    with FFig(ncols=2, show=False) as fig:
        fig.plot([1, 2], color="red")
        fig.set_current_axis(1)
        with pytest.raises(ValueError, match="No plot exists yet"):
            _ = fig.last_color
        fig.plot([2, 1], color="green")
        fig.cla()
        with pytest.raises(ValueError, match="No plot exists yet"):
            _ = fig.last_color
        fig.set_current_axis(0)
        assert fig.last_color == "red"


@pytest.mark.parametrize("different_figure", [False, True])
def test_color_history_does_not_follow_moved_artists(*, different_figure: bool) -> None:
    """Moving an artist removes it from its source subplot's color history."""
    with FFig(ncols=2, show=False) as first, FFig(show=False) as second:
        first.plot([1, 2], color="red")
        moved = first.plot([2, 1], color="green")[0]
        target = second if different_figure else first
        if not different_figure:
            target.set_current_axis(1)
        moved.remove()
        target.add_line(moved)
        moved.set_color("blue")

        first.set_current_axis(0)

        assert first.last_color == "red"
        if not different_figure:
            target.set_current_axis(1)
        assert target.last_color == "blue"


def test_detached_subplot_has_no_dataset_color() -> None:
    """A removed axes cannot provide the figure's last dataset color."""
    with FFig(show=False) as fig:
        fig.plot([1, 2], color="red")
        fig.figure.delaxes(fig.ax)
        with pytest.raises(ValueError, match="No plot exists yet"):
            _ = fig.last_color


@pytest.mark.parametrize("method", ["bar", "barh"])
def test_bar_dataset_color_ignores_errorbars(method: str) -> None:
    """Bar colors take precedence over their differently colored error bars."""
    with FFig(show=False) as fig:
        getattr(fig, method)(
            [1, 2], [3, 4], color=["blue", "red"], yerr=0.2, ecolor="green", capsize=4
        )
        np.testing.assert_allclose(to_rgba_array(np.atleast_1d(fig.last_color)), [to_rgba("red")])


@pytest.mark.parametrize(("fmt", "expected"), [("-", "red"), ("none", "green")])
def test_errorbar_dataset_uses_its_primary_representation(fmt: str, expected: str) -> None:
    """Use the data line, or error bars themselves when no data line was requested."""
    with FFig(show=False) as fig:
        fig.errorbar([1, 2], [3, 4], yerr=0.2, fmt=fmt, color="red", ecolor="green", capsize=4)
        np.testing.assert_allclose(
            to_rgba_array(np.atleast_1d(fig.last_color)), [to_rgba(expected)]
        )


def test_stem_dataset_ignores_stems_and_baseline_colors() -> None:
    """Stem markers provide the dataset color rather than its baseline."""
    with FFig(show=False) as fig:
        fig.stem([1, 2], [3, 4], markerfmt="ro", linefmt="g-", basefmt="b-")
        np.testing.assert_allclose(to_rgba_array(np.atleast_1d(fig.last_color)), [to_rgba("red")])


def test_boxplot_dataset_ignores_summary_artist_colors() -> None:
    """A box's face color represents its dataset."""
    with FFig(show=False) as fig:
        fig.boxplot(
            [[1, 2, 3], [2, 4, 6]],
            patch_artist=True,
            boxprops={"facecolor": "red"},
            medianprops={"color": "green"},
            whiskerprops={"color": "blue"},
        )
        np.testing.assert_allclose(to_rgba_array(np.atleast_1d(fig.last_color)), [to_rgba("red")])


def test_violin_dataset_ignores_summary_artist_colors() -> None:
    """Violin bodies provide the dataset color rather than extrema or mean lines."""
    with FFig(show=False) as fig:
        violin = fig.violinplot([[1, 2, 3], [2, 4, 6]], showmeans=True)
        for body in violin["bodies"]:
            body.set_facecolor("red")
            body.set_alpha(1)
        violin["cbars"].set_color("green")
        np.testing.assert_allclose(to_rgba_array(np.atleast_1d(fig.last_color)), [to_rgba("red")])


@pytest.mark.parametrize("method", ["acorr", "xcorr"])
def test_correlation_dataset_ignores_zero_baseline(method: str) -> None:
    """The correlation values provide the color rather than the zero reference line."""
    with FFig(show=False) as fig:
        args = ([1, 2, 1],) if method == "acorr" else ([1, 2, 1], [1, 1, 2])
        result = getattr(fig, method)(*args, maxlags=1, color="red")
        result[3].set_color("green")
        np.testing.assert_allclose(to_rgba_array(np.atleast_1d(fig.last_color)), [to_rgba("red")])


@pytest.mark.parametrize("method", ["psd", "csd", "cohere"])
def test_numeric_spectral_returns_still_record_the_dataset(method: str) -> None:
    """Plots returning only numeric arrays still contribute their data line's color."""
    signal = np.sin(0.3 * np.arange(256))
    args = (signal,) if method == "psd" else (signal, signal)
    with FFig(show=False) as fig:
        result = getattr(fig, method)(*args, NFFT=64, color="red")
        assert len(result) == 2
        assert fig.last_color == "red"


@pytest.mark.skipif(not hasattr(Axes, "grouped_bar"), reason="Grouped bars require Matplotlib 3.11")
def test_grouped_bar_uses_the_last_dataset_color() -> None:
    """Grouped-bar containers expose their last dataset through the normal color API."""
    with FFig(show=False) as fig:
        fig.set_cycle({"first": "green", "last": "red"}, ["first", "last"], ["-"])
        fig.grouped_bar([[1, 2], [3, 4]])
        np.testing.assert_allclose(np.asarray(fig.last_color, dtype=float), to_rgba("red"))
