# Copyright (c) 2023 Fabian Stutzki
"""Tests for subplot management in FFig."""

from __future__ import annotations

import pytest

from fast_fig import FFig

SHOW = False


@pytest.mark.parametrize(
    ("grid", "index", "expected"),
    [
        ((2, 3), 3, 3),
        ((1, 3), 2, 2),
        ((3, 1), 2, 2),
        ((1, 1), 0, 0),
        ((2, 3), -1, 5),
        ((2, 3), 6, 0),
        ((2, 3), None, 1),
    ],
)
def test_set_current_axis_routes_plot_without_clearing(
    grid: tuple[int, int], index: int | None, expected: int
) -> None:
    """Direct selection routes new artists and preserves plots on other axes."""
    nrows, ncols = grid
    with FFig(nrows=nrows, ncols=ncols, show=SHOW) as fig:
        fig.plot([0, 1], [2, 3])

        fig.set_current_axis(index)
        fig.plot([0, 1], [4, 5])

        assert len(fig.figure.axes) == nrows * ncols
        assert [len(axis.lines) for axis in fig.figure.axes] == [
            int(slot == 0) + int(slot == expected) for slot in range(nrows * ncols)
        ]


def test_subplot_nrows() -> None:
    """Test subplot with nrows."""
    fig = FFig(show=SHOW)
    fig.subplot(nrows=3)
    fig.plot()
    assert len(fig.axes) == 3, "Subplot(nrows=3) should give 3 axis."
    fig.close()


def test_subplot_ncols() -> None:
    """Test subplot with ncols."""
    fig = FFig(show=SHOW)
    fig.subplot(nrows=4)
    fig.plot()
    assert len(fig.axes) == 4, "Subplot(ncols=4) should give 4 axis."
    fig.close()


def test_subplot_nrows_cols() -> None:
    """Test subplot with nrows, ncols and index."""
    fig = FFig(show=SHOW)
    fig.subplot(nrows=4, ncols=3, index=4)
    fig.plot()
    assert (fig.nrows, fig.ncols) == (
        4,
        3,
    ), "Subplot(nrows=4, ncols=3) should give 4x3 plots."
    assert fig.index == 4, "subplot(index=4) should set current axe number to 4"
    fig.close()


def test_subplot_index() -> None:
    """Test subplot with index."""
    fig = FFig(show=SHOW, nrows=4, ncols=3)
    fig.set_current_axis(index=4)
    fig.plot()
    assert fig.index == 4, "subplot(index=4) should set current axe number to 4"
    fig.close()


def test_subplot_arg() -> None:
    """Test subplot with index."""
    fig = FFig(show=SHOW, nrows=4, ncols=3)
    fig.set_current_axis(3)
    fig.plot()
    assert fig.index == 3, "subplot(index=4) should set current axe number to 4"
    fig.close()


def test_subplot_args() -> None:
    """Test subplot with various argument combinations."""
    with FFig(show=SHOW) as fig:
        # Test 3 arguments: nrows, ncols, index
        fig.subplot(2, 2, 1)
        assert fig.nrows == 2
        assert fig.ncols == 2
        assert fig.index == 1

        # Test 2 arguments: nrows, ncols (index defaults to 0)
        fig.subplot(3, 1)
        assert fig.nrows == 3
        assert fig.ncols == 1
        assert fig.index == 0

        # Test invalid arguments
        with pytest.raises(ValueError, match="Invalid arguments for subplot"):
            fig.subplot(1, 2, 3, 4)


def test_next_axis_2d() -> None:
    """Test next_axis in a 2D subplot grid."""
    with FFig(nrows=2, ncols=2, show=SHOW) as fig:
        # Initial index should be 0 (0,0)
        assert fig.index == 0
        fig.next_axis()
        assert fig.index == 1
        fig.next_axis()
        assert fig.index == 2
        fig.next_axis()
        assert fig.index == 3
        # Should wrap around or continue incrementing?
        # Actually set_current_axis handles it.
        fig.next_axis()
        assert fig.index == 0  # It wraps around


@pytest.mark.parametrize(
    ("args", "options", "replacement"),
    [
        ((1,), {}, r"set_current_axis\(1\)"),
        ((), {"index": 2}, r"set_current_axis\(2\)"),
        ((), {}, r"next_axis\(\)"),
    ],
)
def test_subplot_never_selects(
    args: tuple[int, ...], options: dict[str, int], replacement: str
) -> None:
    """One missing argument must not decide between selecting and erasing."""
    with FFig(ncols=3, show=SHOW) as fig:
        (line,) = fig.plot([1, 2])
        with pytest.raises(TypeError, match=replacement):
            fig.subplot(*args, **options)
        assert fig.index == 0
        assert fig.lines == [line]


def test_subplot_spacing_coverage() -> None:
    """Test coverage for subplot spacing adjustments."""
    with FFig(nrows=2, ncols=2, hspace=0.5, wspace=0.5, show=SHOW) as fig:
        fig.set_parameters()


def test_subplot_none_nrows() -> None:
    """Test subplot with nrows=None."""
    with FFig(show=SHOW) as fig:
        fig.subplot(nrows=None, ncols=2)
        assert fig.nrows == 1
        assert fig.ncols == 2


def test_selected_axes_can_be_a_twin_of_the_same_figure() -> None:
    """Plot on a twin, then return to the grid; reject axes of another figure."""
    with FFig(ncols=2, show=SHOW) as fig, FFig(show=SHOW) as other:
        fig.ax = twin = fig.twinx()
        assert fig.plot([1, 2])[0].axes is twin
        assert fig.index == 0

        fig.ax = fig.axes[1]
        assert fig.index == 1

        with pytest.raises(ValueError, match="do not belong"):
            fig.ax = other.ax
        with pytest.raises(TypeError, match="Expected Matplotlib axes"):
            fig.ax = 0
        assert fig.ax is fig.axes[1]


@pytest.mark.parametrize("name", ["index", "nrows", "axes", "figure", "lines"])
def test_grid_state_is_read_only(name: str) -> None:
    """Changing reported state without changing the grid is an error."""
    with FFig(show=SHOW) as fig, pytest.raises(AttributeError, match=name):
        setattr(fig, name, 5)
