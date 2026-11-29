# Copyright (c) 2023 Fabian Stutzki
"""Tests for basic plotting functionality in FFig."""

from __future__ import annotations

from typing import TYPE_CHECKING

import matplotlib as mpl
import numpy as np
import numpy.typing as npt
import pandas as pd
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg

from fast_fig import FFig

if TYPE_CHECKING:
    from pathlib import Path

SHOW = False  # Set to False for automated tests
RNG = np.random.default_rng(42)


def test_ffig() -> None:
    """Test basic plot."""
    fig = FFig(show=SHOW)
    fig.plot()
    assert len(fig.current_axis._children) == 2, "Simple plot should generate two lines!"  # noqa: SLF001
    fig.close()


def test_ffig_args() -> None:
    """Test basic plot."""
    fig = FFig("l", 2, 1, show=SHOW)
    fig.plot()
    assert len(fig.current_axis._children) == 2, "Simple plot should generate two lines!"  # noqa: SLF001
    fig.close()


@pytest.mark.parametrize(
    "data",
    [
        [2, 4, 8],
        np.array([2, 4, 8]),
        np.array([[2], [4], [8]]),
        np.array([[2, 4, 8]]),
    ],
    ids=["list", "array", "column-vector", "row-vector"],
)
def test_plot_1d(data: npt.ArrayLike) -> None:
    """Vectors use generated x coordinates regardless of their storage shape."""
    with FFig(show=SHOW) as fig:
        lines = fig.plot(data)
        assert len(lines) == 1
        np.testing.assert_array_equal(lines[0].get_xdata(), [0, 1, 2])
        np.testing.assert_array_equal(lines[0].get_ydata(), [2, 4, 8])


@pytest.mark.parametrize(
    ("data", "expected_x", "expected_y"),
    [
        pytest.param(
            np.array([[1, 10, 100, 1000], [2, 20, 200, 2000]]),
            [1, 2],
            [[10, 20], [100, 200], [1000, 2000]],
            id="wide-array",
        ),
        pytest.param(
            [[1, 10, 100], [2, 20, 200], [3, 30, 300]],
            [1, 2, 3],
            [[10, 20, 30], [100, 200, 300]],
            id="square-list",
        ),
    ],
)
def test_plot_mat(data: npt.ArrayLike, expected_x: list[int], expected_y: list[list[int]]) -> None:
    """The first column supplies x and every remaining column supplies one dataset."""
    with FFig(show=SHOW) as fig:
        lines = fig.plot(data, "--")
        assert len(lines) == len(expected_y)
        for line, values in zip(lines, expected_y, strict=True):
            np.testing.assert_array_equal(line.get_xdata(), expected_x)
            np.testing.assert_array_equal(line.get_ydata(), values)
            assert line.get_linestyle() == "--"


def test_plot_list() -> None:
    """Test plot of a list."""
    with FFig("l", 2, 1, show=SHOW) as fig:
        fig.plot([1, 2, 3], [1, 1, 3])
        assert len(fig.current_axis._children) == 1, (  # noqa: SLF001
            "Simple plot with list should generate one line!"
        )


def test_plot_lol() -> None:
    """Test plot of a list of lists."""
    with FFig("l", 2, 1, show=SHOW) as fig:
        fig.plot([1, 2, 3], [[1, 1, 3], [1, 2, 1]])
        assert len(fig.current_axis._children) == 2, (  # noqa: SLF001
            "Simple plot with list should generate two lines!"
        )


def test_plot_lol_arg() -> None:
    """Test plot of a list of lists with additional argument."""
    with FFig("l", 2, 1, show=SHOW) as fig:
        fig.plot([1, 2, 3], [[1, 1, 3], [1, 2, 1]], "--")
        assert len(fig.current_axis._children) == 2, (  # noqa: SLF001
            "Simple plot with list should generate two lines!"
        )


def test_semilogx() -> None:
    """Test plot with logarithmic x-axis."""
    with FFig(show=SHOW) as fig:
        fig.semilogx(RNG.standard_normal(5))
        assert len(fig.current_axis._children) == 1, (  # noqa: SLF001
            "Plot with one vector should generate one line!"
        )


def test_semilogy() -> None:
    """Test plot with logarithmic y-axis."""
    with FFig(show=SHOW) as fig:
        fig.semilogy(RNG.standard_normal(5))
        assert len(fig.current_axis._children) == 1, (  # noqa: SLF001
            "Plot with one vector should generate one line!"
        )


def test_plot_dataframe() -> None:
    """Test plot of pandas DataFrame with two columns and index."""
    fig = FFig(show=SHOW)

    # Create a test DataFrame
    index = pd.date_range("2024-01-01", periods=5, freq="D")
    df = pd.DataFrame(
        {
            "A": [1, 2, 3, 4, 5],
            "B": [2, 4, 6, 8, 10],
        },
        index=index,
    )

    fig.plot(df)
    assert len(fig.current_axis._children) == 2, (  # noqa: SLF001
        "Plot with DataFrame of two columns should generate two lines!"
    )
    assert fig.current_axis.get_xlabel() == "Date", (
        "xlabel should default to index name for DataFrame!"
    )
    fig.close()


@pytest.mark.parametrize("method", ["plot", "semilogx", "semilogy"])
def test_dataframe_plot_error_keeps_successful_column_color(method: str) -> None:
    """A later column error preserves the color of a line already created."""
    data = pd.DataFrame({"valid": [1, 2], "invalid": [object(), object()]}, index=[1, 2])
    with FFig(show=SHOW) as fig:
        with pytest.raises(TypeError):
            getattr(fig, method)(data)
        (line,) = fig.current_axis.lines
        assert line.get_label() == "valid"
        np.testing.assert_array_equal(line.get_xydata(), [[1, 1], [2, 2]])
        np.testing.assert_allclose(
            np.asarray(fig.last_color, dtype=float), np.asarray(line.get_color(), dtype=float)
        )
        if method != "plot":
            assert getattr(fig.current_axis, f"get_{method[-1]}scale")() == "log"


@pytest.mark.parametrize("plot_method", ["bar", "bar_plot"])
def test_bar_plot_after_scatter(plot_method: str) -> None:
    """Both bar entry points preserve heights, positions, and colors after scatter."""
    with FFig(show=SHOW) as fig:
        fig.scatter([1, 2], [2, 1], color="blue")
        bars = getattr(fig, plot_method)([1, 2, 3], [4, 5, 6], color=["red", "green", "orange"])
        FigureCanvasAgg(fig.handle_fig).draw()
        assert len(fig.handle_fig.axes[0].patches) == 3
        np.testing.assert_allclose([bar.get_height() for bar in bars], [4, 5, 6])
        np.testing.assert_allclose([bar.get_x() + bar.get_width() / 2 for bar in bars], [1, 2, 3])
        np.testing.assert_allclose(
            [bar.get_facecolor() for bar in bars],
            mpl.colors.to_rgba_array(["red", "green", "orange"]),
        )


def test_pcolor_square() -> None:
    """Test pcolor_square method."""
    with FFig(show=SHOW) as fig:
        data = RNG.random((10, 10))
        fig.pcolor_square(data)
        assert fig.handle_surface is not None


@pytest.mark.parametrize("plot_method", ["plot", "semilogx", "semilogy", "scatter"])
def test_fill_between(plot_method: str) -> None:
    """Fill inherits the latest color from common plotting methods."""
    with FFig(show=SHOW) as fig:
        x = np.linspace(0.1, 1, 10)
        y1 = x
        y2 = x**2
        getattr(fig, plot_method)(x, y1, color="red")
        poly = fig.fill_between(x, y1, y2)
        assert isinstance(poly, mpl.collections.PolyCollection)
        np.testing.assert_allclose(poly.get_facecolor(), [mpl.colors.to_rgba("red", alpha=0.1)])


def test_plot_matrix_columns() -> None:
    """Tall matrices retain their sample rows without inferred transposition."""
    with FFig(show=SHOW) as fig:
        data = np.array([[1, 10, 100], [2, 20, 200], [3, 30, 300], [4, 40, 400]])
        lines = fig.plot(data)
        assert len(lines) == 2
        np.testing.assert_array_equal(lines[0].get_xdata(), [1, 2, 3, 4])
        np.testing.assert_array_equal(lines[0].get_ydata(), [10, 20, 30, 40])
        np.testing.assert_array_equal(lines[1].get_ydata(), [100, 200, 300, 400])


@pytest.mark.parametrize(
    ("x", "y", "expected_coordinates"),
    [
        (
            np.array([[1, 10], [2, 20], [3, 30]]),
            [4, 5, 6],
            [([1, 2, 3], [4, 5, 6]), ([10, 20, 30], [4, 5, 6])],
        ),
        (np.array([[1, 10]]), np.array([[4, 40]]), [([1], [4]), ([10], [40])]),
    ],
    ids=["shared-y", "single-sample-columns"],
)
def test_plot_explicit_matrix_coordinates(
    x: npt.ArrayLike,
    y: npt.ArrayLike,
    expected_coordinates: list[tuple[list[int], list[int]]],
) -> None:
    """Explicit x/y arguments retain Matplotlib's multiple-column coordinate semantics."""
    with FFig(show=SHOW) as fig:
        lines = fig.plot(x, y)
        assert len(lines) == len(expected_coordinates)
        for line, (expected_x, expected_y) in zip(lines, expected_coordinates, strict=True):
            np.testing.assert_array_equal(line.get_xdata(), expected_x)
            np.testing.assert_array_equal(line.get_ydata(), expected_y)


def test_plot_dataframe_index_name() -> None:
    """Test plot with DataFrame that has a named index."""
    df = pd.DataFrame({"A": [1, 2, 3]}, index=[10, 20, 30])
    df.index.name = "MyIndex"
    with FFig(show=SHOW) as fig:
        fig.plot(df)
        assert fig.current_axis.get_xlabel() == "MyIndex"


def test_colorbar() -> None:
    """Test colorbar method."""
    with FFig(show=SHOW) as fig:
        data = RNG.standard_normal((10, 10))
        fig.pcolor(data)
        cb = fig.colorbar(label="Test Label")
        assert cb is not None
        assert cb.ax.get_ylabel() == "Test Label"


def test_watermark(tmp_path: Path) -> None:
    """Test watermark method."""
    # Create a dummy image
    img_path = tmp_path / "watermark.png"
    fig_temp = mpl.figure.Figure()
    _ = FigureCanvasAgg(fig_temp)
    fig_temp.savefig(img_path)

    with FFig(show=SHOW) as fig:
        fig.watermark(img_path)
        # Check if figimage was called (it adds to images list)
        assert len(fig.handle_fig.images) > 0

    with FFig(show=SHOW) as fig, pytest.raises(FileNotFoundError):
        fig.watermark("non_existent.png")


def test_legend_empty_plot() -> None:
    """Test legend with no plot objects."""
    with FFig(show=SHOW) as fig:
        # Should not raise error and not create legend
        fig.legend()
        assert fig.current_axis.get_legend() is None


def test_legend_with_labels() -> None:
    """Test legend with explicit labels."""
    with FFig(show=SHOW) as fig:
        fig.plot([1, 2], [3, 4])
        fig.legend(labels=["New Label"])
        axis = fig.current_axis
        assert axis is not None
        legend = axis.get_legend()
        assert legend is not None
        FigureCanvasAgg(fig.handle_fig).draw()
        assert [text.get_text() for text in legend.get_texts()] == ["New Label"]


def test_legend_entries_check() -> None:
    """Test legend_entries and legend_count."""
    with FFig(show=SHOW) as fig:
        fig.plot([1, 2], [3, 4], label="Test")
        handles, labels = fig.legend_entries()
        assert len(handles) == 1
        assert labels[0] == "Test"
        assert fig.legend_count() == 1
