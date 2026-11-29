# Copyright (c) 2023 Fabian Stutzki
"""Verify matching reference for FaSt_Fig."""

# %%
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final

import matplotlib as mpl
import numpy as np
import pytest
from matplotlib import pyplot as plt
from matplotlib.testing.compare import compare_images

from fast_fig import FFig

if TYPE_CHECKING:
    from collections.abc import Iterator

REFERENCE_PATH: Final = Path(__file__).resolve().parent / "references"
# RMS on an 8-bit channel scale: allow small antialiasing differences, not shifted plots.
IMAGE_TOLERANCE: Final = 1.0


# %%
@pytest.fixture(autouse=True)
def render_with_agg() -> Iterator[None]:
    """Use headless Agg with stock Matplotlib settings around the FFig presets."""
    previous_backend = mpl.get_backend()
    plt.switch_backend("Agg")
    try:
        with mpl.rc_context():
            mpl.rcdefaults()
            yield
    finally:
        plt.switch_backend(previous_backend)


def assert_reference_image(actual: Path) -> None:
    """Compare the saved PNG with its independently stored reference."""
    expected = REFERENCE_PATH / actual.name
    assert actual.is_file(), f"Image not created: {actual}"
    assert expected.is_file(), f"Reference image missing: {expected}"
    difference = compare_images(str(expected), str(actual), tol=IMAGE_TOLERANCE)
    assert difference is None, difference


# %%
def test_subplot2(tmp_path: Path) -> None:
    """Test subplot with 2 plots."""
    test_file = tmp_path / "test_subplot2.png"
    with FFig(nrows=2, show=False) as fig:
        fig.plot([1, 2, 3, 1, 2, 3, 4, 1, 1])
        fig.set_title("First data set")
        fig.subplot()
        assert fig.subplot_index == 1, "Current axe number should be 1"
        fig.plot([0, 1, 2, 3, 4], [0, 1, 1, 2, 3], label="random")
        fig.legend()
        fig.grid()
        fig.set_xlabel("Data")
        fig.save(test_file)
    assert_reference_image(test_file)


# %%
def test_subplot6(tmp_path: Path) -> None:
    """Test subplot with 6 plots."""
    test_file = tmp_path / "test_subplot6.png"
    with FFig("l", nrows=2, ncols=3, isubplot=1, show=False) as fig:
        assert fig.subplot_index == 1, "Current axe number should be 1"
        fig.plot([1, 2, 3, 1, 2, 3, 4, 1, 1])
        fig.set_title("Plot 2")
        fig.next_axis()
        assert fig.subplot_index == 2, "Current axe number should be 2"
        fig.plot([1, 2, 3, 1, 2, 3, 4])
        fig.set_title("Plot 3")
        fig.set_current_axis(5)
        assert fig.subplot_index == 5, "Current axe number should be 5"
        fig.plot([2, 3, 4, 1, 1])
        fig.set_title("Plot 6")
        fig.save(test_file)
    assert_reference_image(test_file)


# %%
def test_subplot2x2(tmp_path: Path) -> None:
    """Test subplot with 4 plots."""
    test_file = tmp_path / "test_subplot2x2.png"
    test_data = np.array(
        [
            [
                -0.83722053,
                -0.51003761,
                0.4682258,
                -0.23955723,
                -0.86086072,
                -1.66734963,
                -1.57778298,
                1.17874921,
                2.0594913,
                -0.45492548,
            ],
            [
                0.84123257,
                1.08339579,
                -1.56462187,
                0.55017709,
                -0.00619132,
                0.24243796,
                0.76902829,
                0.18287101,
                -2.0649845,
                1.58538508,
            ],
        ]
    )

    with FFig("l", show=False) as fig:
        fig.subplot(2, 2, sharex=True)
        fig.pcolor(test_data)
        fig.next_axis()
        assert fig.subplot_index == 1, "Current axe number should be 1"
        fig.scatter(test_data, test_data)
        fig.set_current_axis(3)
        assert fig.subplot_index == 3, "Current axe number should be 3"
        fig.plot(test_data.T)
        fig.save(test_file)
    assert_reference_image(test_file)


# %%
def test_pcolor(tmp_path: Path) -> None:
    """Test pcolor with Gaussian."""
    test_file = tmp_path / "test_pcolor.png"
    xvec = np.arange(-50e-6, 50e-6, 0.1e-6)
    xmesh, ymesh = np.meshgrid(xvec, xvec)
    r_gauss = 15e-6 / 2
    e_gauss = np.exp(-(xmesh**2 + ymesh**2) / r_gauss**2)

    with FFig(show=False) as fig:
        fig.pcolor(e_gauss)
        fig.contour(e_gauss, [0.1], colors="white")
        fig.save(test_file)
    assert_reference_image(test_file)


# %%
def test_pcolor_log(tmp_path: Path) -> None:
    """Test pcolor with logarithmic scaling."""
    test_file = tmp_path / "test_pcolor_log.png"

    xvec = np.arange(-50e-6, 50e-6, 0.1e-6)
    xmesh, ymesh = np.meshgrid(xvec, xvec)
    r_gauss = 15e-6 / 2
    e_gauss = np.exp(-(xmesh**2 + ymesh**2) / r_gauss**2)

    with FFig(show=False) as fig:
        fig.pcolor_log(e_gauss, vmin=1e-10, vmax=1)
        fig.colorbar()
        fig.save(test_file)
    assert_reference_image(test_file)


# %%
def test_legend(tmp_path: Path) -> None:
    """Test legend function."""
    test_file = tmp_path / "test_legend.png"
    with FFig("OL", show=False) as fig:
        fig.set_ylim(-10, 2)
        fig.plot([1, 2, 3, 4, 5, 6], [0.2, 0.4, 0.5, 0.3, 0.1, 0], label="Test")
        fig.plot([1, 2, 3, 4, 5, 6], [0.1, 0.2, 0.4, 0.5, 0.2, 0.1], label="Test")
        fig.legend()
        fig.grid()
        assert fig.legend_count() == 2, "Legend count should be 2"
        fig.save(test_file)
    assert_reference_image(test_file)
