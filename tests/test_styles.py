# Copyright (c) 2023 Fabian Stutzki
"""Verify figure-local style defaults through the public plotting interface."""

from __future__ import annotations

from typing import Literal, assert_never

import matplotlib as mpl
import matplotlib.pyplot as plt
import pytest

from fast_fig import FFig


def test_ffig_preserves_surrounding_matplotlib_defaults() -> None:
    """Constructing and using an FFig does not restyle unrelated Matplotlib figures."""
    with (
        mpl.rc_context({"font.size": 11, "font.family": "sans-serif", "lines.linewidth": 3}),
        FFig(fontsize=8, fontfamily="serif", linewidth=1, show=False) as fig,
    ):
        fig.plot([1, 2], label="Dataset")
        fig.set_title("Title")
        fig.legend()
        plain = plt.figure()
        try:
            axis = plain.subplots()
            line = axis.plot([1, 2])[0]
            assert line.get_linewidth() == 3
            assert axis.xaxis.label.get_fontsize() == 11
            assert axis.xaxis.label.get_fontfamily() == ["sans-serif"]
        finally:
            plt.close(plain)


@pytest.mark.parametrize("operation", ["existing", "clear", "subplot", "cla"])
@pytest.mark.parametrize("method", ["plot", "step"])
def test_figure_retains_style_after_another_figure(
    operation: Literal["existing", "clear", "subplot", "cla"], method: str
) -> None:
    """Existing, replaced, and cleared axes keep their figure's plotting and text defaults."""
    with (
        mpl.rc_context({"axes.titlesize": "large", "legend.fontsize": "medium"}),
        FFig(fontsize=8, fontfamily="serif", linewidth=1, show=False) as first,
        FFig(fontsize=20, fontfamily="monospace", linewidth=7, show=False) as second,
    ):
        match operation:
            case "existing":
                pass
            case "clear":
                first.clear()
            case "subplot":
                first.subplot(1, 2)
            case "cla":
                first.cla()
            case unreachable:
                assert_never(unreachable)
        line = getattr(first, method)([0, 1], [1, 2], label="Dataset")[0]
        title = first.set_title("First")
        label = first.set_xlabel("x")
        text = first.text(0, 0, "Text")
        first.legend()
        twin = first.twinx()
        second_line = second.plot([2, 1])[0]

        assert line.get_linewidth() == 1
        assert title.get_fontsize() == pytest.approx(9.6)
        assert title.get_fontfamily() == ["serif"]
        assert label.get_fontsize() == 8
        assert text.get_fontsize() == 8
        assert text.get_fontfamily() == ["serif"]
        assert first.current_axis.get_legend().get_texts()[0].get_fontsize() == 8
        assert twin.yaxis.label.get_fontsize() == 8
        assert second_line.get_linewidth() == 7


def test_explicit_artist_styles_override_figure_defaults() -> None:
    """Per-call formatting takes precedence over a figure's template."""
    with FFig(fontsize=8, fontfamily="serif", linewidth=1, show=False) as fig:
        line = fig.plot([1, 2], linewidth=4)[0]
        title = fig.set_title("Title", fontsize=15, fontfamily="monospace")
        assert line.get_linewidth() == 4
        assert title.get_fontsize() == 15
        assert title.get_fontfamily() == ["monospace"]


def test_failed_plot_restores_surrounding_style() -> None:
    """A plotting error does not leave the figure's temporary defaults installed."""
    with (
        mpl.rc_context({"font.size": 11, "lines.linewidth": 3}),
        FFig(fontsize=8, linewidth=1, show=False) as fig,
    ):
        with pytest.raises(ValueError, match="same first dimension"):
            fig.plot([1, 2], [1])
        assert mpl.rcParams["font.size"] == 11
        assert mpl.rcParams["lines.linewidth"] == 3
