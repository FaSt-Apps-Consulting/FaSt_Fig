# Copyright (c) 2023 Fabian Stutzki
"""Tests for FFig lifecycle (context manager, clear, close)."""

from __future__ import annotations

import logging
import subprocess
import sys
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import pytest
from matplotlib.colors import to_rgba

from fast_fig import FFig, FigPresets

if TYPE_CHECKING:
    from pathlib import Path

    from matplotlib.figure import Figure

SHOW = False


def test_context_manager() -> None:
    """Test using FFig as a context manager."""
    with FFig(show=SHOW) as fig:
        fig.plot([1, 2, 3])
        assert len(fig.current_axis._children) == 1, "Plot should generate one line"  # noqa: SLF001

    # After context exit, figure should be closed
    assert plt.fignum_exists(fig.handle_fig.number) is False, (
        "Figure should be closed after context exit"
    )


def test_context_manager_closes_without_suppressing_body_error() -> None:
    """An exceptional context exit deregisters the figure and lets the error escape."""
    error = RuntimeError("body failure")
    fig = FFig(show=SHOW)
    number = fig.handle_fig.number
    assert plt.fignum_exists(number)

    with pytest.raises(RuntimeError) as caught, fig:
        raise error

    assert caught.value is error
    assert not plt.fignum_exists(number)


@pytest.mark.parametrize(("nrows", "ncols", "index"), [(1, 1, 0), (2, 2, 3)])
@pytest.mark.parametrize("clear_method", ["clear", "clf"])
def test_clear(nrows: int, ncols: int, index: int, clear_method: str) -> None:
    """Clearing restores attached axes and preserves the selected subplot."""
    fig = FFig(nrows=nrows, ncols=ncols, sharex=True, sharey=True, show=SHOW)
    fig.set_cycle({"red": "red"}, ["red"], ["--"])
    fig.subplot(index)
    fig.plot([1, 2, 3])
    assert len(fig.current_axis._children) == 1, "Plot should generate one line"  # noqa: SLF001

    # Test successful clear
    assert getattr(fig, clear_method)(keep_observers=True) is None
    assert len(fig.handle_fig.axes) == nrows * ncols
    assert fig.current_axis in fig.handle_fig.axes
    assert fig.subplot_index == index
    assert len(fig.current_axis._children) == 0, "Clear should remove all plot elements"  # noqa: SLF001

    # Test reuse after clear
    line = fig.plot([4, 5, 6])[0]
    assert line.axes in fig.handle_fig.axes
    assert line.get_linestyle() == "--"
    assert to_rgba(line.get_color()) == to_rgba("red")
    if nrows * ncols > 1:
        first_axis = fig.handle_fig.axes[0]
        assert first_axis.get_shared_x_axes().joined(first_axis, fig.current_axis)
        assert first_axis.get_shared_y_axes().joined(first_axis, fig.current_axis)
    assert len(fig.current_axis._children) == 1, "Should be able to plot after clear"  # noqa: SLF001
    fig.close()


def test_close_is_idempotent_and_allows_reuse_without_registration(tmp_path: Path) -> None:
    """The closed figure remains usable without replacing its native figure or opening a window."""
    with FFig(show=SHOW) as other:
        registered = plt.get_fignums()
        with FFig(show=SHOW) as fig:
            native = fig.handle_fig
            assert native.number in plt.get_fignums()
            assert fig.close() is None
            assert fig.close() is None
            assert plt.get_fignums() == registered

            (line,) = fig.plot([1, 2, 3])
            assert line.axes is fig.current_axis
            assert fig.clear() is None
            (line,) = fig.plot([4, 5, 6])
            assert tuple(native.axes[0].lines) == (line,)
            path = tmp_path / "closed.png"
            assert fig.save(path) == [path]
            assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            assert plt.get_fignums() == registered
            assert plt.gcf() is other.handle_fig


@pytest.mark.parametrize("clear_method", ["clear", "clf"])
@pytest.mark.parametrize("keep_observers", [False, True])
def test_clear_controls_later_native_axes_notifications(
    clear_method: str, *, keep_observers: bool
) -> None:
    """Require the native observer to fire on a subsequent change only when retained."""
    with FFig(ncols=2, isubplot=1, show=SHOW) as fig:
        native = fig.handle_fig
        events: list[int] = []
        native.add_axobserver(lambda figure: events.append(len(figure.axes)))
        old_title = native.suptitle("Old title")

        getattr(fig, clear_method)(keep_observers=keep_observers)

        assert native.gca() is fig.current_axis
        new_title = native.suptitle("New title")
        assert new_title is not old_title
        assert native.texts == [new_title]
        events.clear()
        native.sca(native.axes[0])
        assert events == ([2] if keep_observers else [])


def test_repr_str() -> None:
    """Test __repr__ and __str__ methods."""
    with FFig(template="s", nrows=2, ncols=3, show=SHOW) as fig:
        r = repr(fig)
        s = str(fig)
        assert "FFig" in r
        assert "template='s'" in r
        assert "nrows=2" in r
        assert "ncols=3" in r
        assert "2x3 subplots" in s


def test_getattr_delegation() -> None:
    """Test __getattr__ delegation to internal handles."""
    with FFig(show=SHOW) as fig:
        # Should delegate to current_axis (Axes object)
        assert hasattr(fig, "get_title")
        assert callable(fig.get_title)

        # Should delegate to handle_fig (Figure object)
        assert hasattr(fig, "get_size_inches")

        # Non-existent attribute should raise AttributeError
        with pytest.raises(AttributeError, match="cannot be processed"):
            _ = fig.non_existent_attribute


@pytest.mark.parametrize(
    "method",
    [
        "get_title",
        "get_xlabel",
        "set_xlabel",
        "get_xlim",
        "get_ylim",
        "set_xscale",
        "set_yscale",
        "set_prop_cycle",
        "set_facecolor",
        "tick_params",
        "format_coord",
    ],
)
def test_non_plot_delegation_preserves_bound_methods(method: str) -> None:
    """Forward ordinary axes methods with their original binding and metadata."""
    with FFig(show=SHOW) as fig:
        native = getattr(fig.current_axis, method)
        forwarded = getattr(fig, method)
        assert forwarded == native
        assert forwarded.__self__ is fig.current_axis
        assert forwarded.__func__ is native.__func__


@pytest.mark.parametrize("method", ["set_title", "twinx"])
def test_style_delegation_preserves_native_metadata(method: str) -> None:
    """Scoped artist-creation calls expose the native method through their metadata."""
    with FFig(show=SHOW) as fig:
        native = getattr(fig.current_axis, method)
        forwarded = getattr(fig, method)
        assert forwarded.__wrapped__ == native
        assert forwarded.__name__ == native.__name__
        assert forwarded.__doc__ == native.__doc__


@pytest.mark.parametrize(("method", "args"), [("get_title", ()), ("set_title", ("Title",))])
def test_non_plot_calls_do_not_reset_custom_axis_cycles(method: str, args: tuple[str, ...]) -> None:
    """Reading or formatting a custom axis does not install FFig's cycle."""
    with FFig(show=SHOW) as fig:
        axis = fig.current_axis.twinx()
        axis.set_prop_cycle(color=["magenta"])
        fig.current_axis = axis
        getattr(fig, method)(*args)
        line = axis.plot([1, 2])[0]
        assert to_rgba(line.get_color()) == (1, 0, 1, 1)


def test_delegated_setter_returns_the_original_artist() -> None:
    """Forwarding a setter preserves its normal result and visible state."""
    with FFig(show=SHOW) as fig:
        title = fig.set_title("Title")
        assert title is fig.current_axis.title
        assert fig.get_title() == "Title"


def test_error_handling_logging(caplog: pytest.LogCaptureFixture) -> None:
    """Test that exceptions in try-except blocks are logged."""
    with FFig(show=SHOW) as fig:
        # Mock tight_layout to fail
        def fail_tight_layout(**_kwargs: float | tuple[float, float, float, float] | None) -> None:
            msg = "Mock failure"
            raise ValueError(msg)

        fig.handle_fig.tight_layout = fail_tight_layout

        with caplog.at_level(logging.ERROR):
            fig.set_parameters()
            assert "set_parameters(): Tight layout cannot be set!" in caplog.text


@pytest.mark.parametrize("method", ["clear", "clf"])
def test_clear_propagates_native_failure(method: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Surface the native error without publishing a new grid."""
    error = AttributeError("native clear failed")

    def fail_clf(*_args: bool, **_kwargs: bool) -> None:
        raise error

    with FFig(show=SHOW) as fig:
        (line,) = fig.plot([1, 2, 3])
        monkeypatch.setattr(fig.handle_fig, "clf", fail_clf)

        with pytest.raises(AttributeError) as caught:
            getattr(fig, method)()

        assert caught.value is error
        assert fig.handle_fig.axes == [fig.current_axis]
        assert tuple(fig.current_axis.lines) == (line,)


def test_close_propagates_native_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Surface close failures and let the caller retry."""
    error = TypeError("native close failed")

    def fail_close(_figure: Figure) -> None:
        raise error

    with FFig(show=SHOW) as fig:
        number = fig.handle_fig.number
        with monkeypatch.context() as patch:
            patch.setattr(plt, "close", fail_close)
            with pytest.raises(TypeError) as caught:
                fig.close()

            assert caught.value is error
            assert plt.fignum_exists(number)

        assert fig.close() is None
        assert not plt.fignum_exists(number)


def test_init_invalid_template() -> None:
    """Report available built-in and custom templates instead of silently falling back."""
    config = FigPresets({"poster": {}})
    with pytest.raises(ValueError, match=r"non_existent.*available.*m,.*poster"):
        FFig(template="non_existent", presets=config, show=SHOW)


def test_main_block() -> None:
    """Test the if __name__ == '__main__': block."""
    script = """
import matplotlib.pyplot as plt
from unittest.mock import patch
with patch('matplotlib.pyplot.show'):
    import fast_fig.class_ffig
"""
    subprocess.run([sys.executable, "-c", script], check=True, env={"PYTHONPATH": "."}, timeout=30)  # noqa: S603
