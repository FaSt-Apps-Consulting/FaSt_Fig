# Copyright (c) 2026 Fabian Stutzki
"""Exercise grid replacement against a live Matplotlib figure."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pytest
from matplotlib.colors import to_rgba
from matplotlib.text import Text

from fast_fig import FFig

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from matplotlib.axes import Axes


@pytest.mark.parametrize(
    ("reject", "error", "field"),
    [
        (lambda fig: fig.subplot(0, 2), ValueError, "nrows|rows"),
        (lambda fig: fig.subplot(2, -1), ValueError, "ncols"),
        (lambda fig: fig.subplot(2.5, 2), TypeError, "nrows"),
        (lambda fig: fig.subplot(2, 2, index=True), TypeError, "index"),
        (lambda fig: fig.set_current_axis(1.5), TypeError, "index"),
        (lambda fig: fig.subplot(2, 2, sharex="invalid"), ValueError, "sharex"),
        (lambda fig: fig.subplot(2, 2, sharey=3), TypeError, "sharey"),
        (lambda fig: fig.subplot(2, 2, wspace=float("inf")), ValueError, "wspace"),
        (lambda fig: fig.subplot(2, 2, wspace=-2), ValueError, "wspace"),
        (lambda fig: fig.subplot(2, 2, hspace="invalid"), TypeError, "hspace"),
    ],
)
def test_rejected_grid_input_preserves_live_figure(
    reject: Callable[[FFig], None], error: type[Exception], field: str
) -> None:
    """Reject bad input without detaching the plotted grid or changing its selection."""
    with FFig(ncols=2, isubplot=1, show=False) as fig:
        native = fig.handle_fig
        axes = native.axes
        line = fig.plot([1, 2])[0]

        with pytest.raises(error, match=field):
            reject(fig)

        assert fig.handle_fig is native
        assert native.axes == axes
        assert fig.current_axis is axes[1]
        assert (fig.subplot_nrows, fig.subplot_ncols, fig.subplot_index) == (1, 2, 1)
        assert list(axes[1].lines) == [line]


@pytest.mark.parametrize("added_axes", [0, 2])
def test_native_grid_failure_preserves_renderable_state(
    added_axes: int, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Keep the original figure usable even if a partially shared grid was added."""
    with FFig(ncols=2, sharex=True, wspace=0.4, isubplot=1, show=False) as fig:
        native = fig.handle_fig
        fig.set_cycle({"red": "red", "blue": "blue"}, ["red", "blue"], ["-"])
        line = fig.plot([1, 2])[0]
        surface = fig.pcolor([[1, 2], [3, 4]])
        colorbar = fig.colorbar()
        title = native.suptitle("Preserved title")
        stamp = native.add_artist(Text(0.5, 0.5, "Preserved stamp"))
        last_color = np.asarray(fig.last_color, dtype=float)
        old_axes = native.axes
        left, right, _ = old_axes
        old_positions = [axis.get_position().bounds for axis in old_axes]
        native.sca(left)
        observed: list[list[Axes]] = []
        native.add_axobserver(lambda figure: observed.append(figure.axes))
        add_subplot = native.add_subplot
        candidates: list[Axes] = []

        def fail_during_construction(*args: int, **kwargs: Axes | None) -> Axes:
            if len(candidates) == added_axes:
                msg = "injected native construction failure"
                raise RuntimeError(msg)
            axis = add_subplot(*args, **kwargs)
            candidates.append(axis)
            return axis

        with monkeypatch.context() as scoped:
            scoped.setattr(native, "add_subplot", fail_during_construction)
            with pytest.raises(RuntimeError, match="injected native"):
                fig.subplot(2, 2, sharex=True, wspace=0.9, hspace=0.5)

        assert native.axes == old_axes
        assert native.gca() is left
        assert observed == []
        assert fig.current_axis is right
        assert (fig.subplot_nrows, fig.subplot_ncols, fig.subplot_index) == (1, 2, 1)
        assert list(right.lines) == [line]
        np.testing.assert_array_equal(line.get_ydata(), [1, 2])
        assert fig.handle_surface is surface
        assert colorbar.mappable is surface
        assert native.texts == [title]
        assert native.artists == [stamp]
        assert left.get_shared_x_axes().joined(left, right)
        assert native.subplotpars.wspace == 0.4
        assert [axis.get_position().bounds for axis in old_axes] == old_positions
        np.testing.assert_allclose(np.asarray(fig.last_color, dtype=float), last_color)
        assert to_rgba(fig.plot([2, 3])[0].get_color()) == to_rgba("blue")
        fig.subplot(0)
        assert fig.plot([3, 4])[0].axes is left
        fig.save(tmp_path / "preserved.png")
        assert (tmp_path / "preserved.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        native.sca(right)
        assert observed == [old_axes]


def test_successful_replacement_clears_native_content_and_renders_new_grid() -> None:
    """Only the new grid and a freshly rendered figure title survive replacement."""
    with FFig(show=False) as fig:
        native = fig.handle_fig
        old_axis = fig.current_axis
        fig.plot([1, 2], label="old line")
        old_title = native.suptitle("Old title")
        native.figimage(np.ones((2, 2)))
        native.legend()
        native.add_artist(Text(0.5, 0.5, "Old stamp"))

        fig.subplot(2, 2, -2, sharex="col", sharey="row", wspace=0.7)

        assert fig.handle_fig is native
        assert isinstance(fig.handle_axis, np.ndarray)
        axes = native.axes
        assert axes == list(fig.handle_axis.flat)
        assert old_axis not in axes
        assert not old_axis.lines
        assert not any((native.texts, native.images, native.legends, native.artists))
        assert fig.current_axis is axes[2]
        assert axes[0].get_shared_x_axes().joined(axes[0], axes[2])
        assert axes[0].get_shared_y_axes().joined(axes[0], axes[1])
        assert not axes[0].get_shared_x_axes().joined(axes[0], axes[1])
        axes[0].set_xlim(2, 7)
        assert axes[2].get_xlim() == (2, 7)
        assert native.subplotpars.wspace == 0.7
        new_title = native.suptitle("New title")
        assert new_title is not old_title
        assert native.gca() is axes[2]
        native.canvas.draw()
        assert native.texts == [new_title]
        assert new_title.get_window_extent().width > 0
