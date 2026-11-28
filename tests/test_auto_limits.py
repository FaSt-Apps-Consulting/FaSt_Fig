# Copyright (c) 2023 Fabian Stutzki
"""Automatic data limits across native artist types."""

import numpy as np
import pytest

from fast_fig import FFig


@pytest.mark.parametrize("dimension", ["x", "y"])
@pytest.mark.parametrize(
    "method_name", ["plot", "scatter", "bar_plot", "fill_between", "pcolor", "mixed"]
)
def test_automatic_limits_fit_all_data(method_name: str, dimension: str) -> None:
    """Tight fitting includes collections, patch widths, and bar baselines."""
    with FFig(show=False) as fig:
        expected = {"x": (2, 6), "y": (3, 9)}
        if method_name == "mixed":
            fig.plot([2, 4], [3, 5])
            fig.scatter([5, 6], [7, 9])
        elif method_name == "bar_plot":
            fig.bar_plot([2, 6], [3, 9], width=1)
            expected = {"x": (1.5, 6.5), "y": (0, 9)}
        elif method_name == "fill_between":
            fig.fill_between([2, 6], [3, 9], [4, 8], color="blue")
        elif method_name == "pcolor":
            fig.pcolor(np.ones((2, 3)))
            expected = {"x": (0, 3), "y": (0, 2)}
        else:
            getattr(fig, method_name)([2, 6], [3, 9])
        getattr(fig.current_axis, f"set_{dimension}lim")(-100, 100)

        getattr(fig, f"set_{dimension}lim")()

        np.testing.assert_allclose(
            getattr(fig.current_axis, f"get_{dimension}lim")(), expected[dimension]
        )


def test_automatic_image_limits_preserve_inversion() -> None:
    """Images fit their pixel extent and retain upper-origin y orientation."""
    with FFig(show=False) as fig:
        fig.imshow(np.arange(6).reshape(2, 3))
        fig.current_axis.set_ylim(100, -100)

        fig.set_xlim()
        fig.set_ylim()

        np.testing.assert_allclose(fig.current_axis.get_xlim(), [-0.5, 2.5])
        np.testing.assert_allclose(fig.current_axis.get_ylim(), [1.5, -0.5])


def test_automatic_limits_refresh_changed_and_removed_data() -> None:
    """Refitting does not reuse stale limits from removed or edited artists."""
    with FFig(show=False) as fig:
        old = fig.scatter([100, 200], [100, 200])
        remaining = fig.scatter([2, 6], [3, 9])
        fig.plot([1, 7], [2, 10])
        old.remove()
        remaining.set_offsets([[4, 5], [8, 12]])

        fig.set_xlim()
        fig.set_ylim()

        np.testing.assert_allclose(fig.current_axis.get_xlim(), [1, 8])
        np.testing.assert_allclose(fig.current_axis.get_ylim(), [2, 12])


def test_tight_limits_and_native_margins_only_affect_selected_dimension() -> None:
    """Refitting re-enables autoscaling and margins remain configurable."""
    with FFig(show=False) as fig:
        fig.scatter([2, 6], [3, 9])
        fig.current_axis.set_ylim(-20, 20)
        fig.current_axis.set_xlim(-100, 100)

        fig.set_xlim()
        fig.margins(x=0.25)

        np.testing.assert_allclose(fig.current_axis.get_xlim(), [1, 7])
        np.testing.assert_allclose(fig.current_axis.get_ylim(), [-20, 20])


def test_shared_limits_include_data_from_sibling_subplots() -> None:
    """Shared axes fit the union of their current data."""
    with FFig(ncols=2, sharex=True, show=False) as fig:
        fig.scatter([2, 6], [3, 9])
        fig.next_axis()
        fig.scatter([10, 12], [3, 9])

        fig.set_xlim()

        for axis in fig.handle_axis.flat:
            np.testing.assert_allclose(axis.get_xlim(), [2, 12])


@pytest.mark.parametrize("dimension", ["x", "y"])
def test_automatic_limits_handle_empty_nonfinite_and_constant_data(dimension: str) -> None:
    """Empty data preserve the view; constant finite values get a usable range."""
    with FFig(show=False) as fig:
        axis = fig.current_axis
        setter = getattr(fig, f"set_{dimension}lim")
        native_setter = getattr(axis, f"set_{dimension}lim")
        getter = getattr(axis, f"get_{dimension}lim")
        native_setter(1, 10)
        fig.scatter([np.nan], [np.nan])
        setter()
        np.testing.assert_allclose(getter(), [1, 10])
        fig.scatter([5], [5])
        setter()
        low, high = getter()
        assert 0 < low < 5 < high < 10


@pytest.mark.parametrize("dimension", ["x", "y"])
def test_logarithmic_limits_ignore_nonpositive_data(dimension: str) -> None:
    """Positive minima survive even when the other dimension is all negative."""
    with FFig(show=False) as fig:
        coordinates = {"x": [-3, -2, -1], "y": [-3, -2, -1]}
        coordinates[dimension] = [-1, 2, 20]
        fig.scatter(coordinates["x"], coordinates["y"])
        getattr(fig, f"set_{dimension}scale")("log")

        getattr(fig, f"set_{dimension}lim")()

        np.testing.assert_allclose(getattr(fig.current_axis, f"get_{dimension}lim")(), [2, 20])


@pytest.mark.parametrize("dimension", ["x", "y"])
def test_partial_and_equal_explicit_limits_preserve_other_bound(dimension: str) -> None:
    """Finite partial bounds keep the other edge; equal limits remain unchanged."""
    with FFig(show=False) as fig:
        getter = getattr(fig.current_axis, f"get_{dimension}lim")
        setter = getattr(fig, f"set_{dimension}lim")
        setter(0, 10)

        setter(2)
        np.testing.assert_allclose(getter(), [2, 10])
        setter(10)
        np.testing.assert_allclose(getter(), [2, 10])
        setter([4, 4])
        np.testing.assert_allclose(getter(), [2, 10])
