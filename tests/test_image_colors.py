# Copyright (c) 2026 Fabian Stutzki
"""Verify bounded image color lookup and independent color values."""

from __future__ import annotations

import tracemalloc

import numpy as np
import numpy.typing as npt
import pytest
from matplotlib.colors import Normalize

from fast_fig import FFig


def test_image_color_lookup_has_bounded_allocation_and_retention() -> None:
    """Reading one pixel's color neither maps nor retains a whole-image RGBA buffer."""
    pixels = np.zeros((512, 512), dtype=np.float32)
    pixels[-1, -1] = 1
    with FFig(show=False) as fig:
        image = fig.imshow(pixels, cmap="gray")
        tracemalloc.start()
        try:
            color = np.asarray(fig.last_color)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        np.testing.assert_allclose(color, (1, 1, 1, 1))
        assert peak < 1_000_000
        backing = color
        while isinstance(backing.base, np.ndarray):
            backing = backing.base
        assert backing.nbytes <= 32
        assert not np.shares_memory(color, image.get_array())


def test_image_color_uses_whole_dataset_when_normalization_was_reset() -> None:
    """Unset normalization bounds come from the whole image, not just its final pixel."""
    with FFig(show=False) as fig:
        image = fig.imshow([[0, 2], [4, 1]], cmap="gray")
        image.set_norm(Normalize())
        color = fig.last_color
        np.testing.assert_allclose(
            np.asarray(color, dtype=float), (0.250980392, 0.250980392, 0.250980392, 1)
        )
        assert image.norm.vmin == 0
        assert image.norm.vmax == 4


@pytest.mark.parametrize("channels", [3, 4])
def test_uint8_image_color_is_normalized(channels: int) -> None:
    """RGB and RGBA byte images return a normalized final pixel."""
    pixels = np.array([[[0, 255, 0, 255], [255, 0, 0, 128]]], dtype=np.uint8)
    with FFig(show=False) as fig:
        fig.imshow(pixels[:, :, :channels])
        np.testing.assert_allclose(
            np.asarray(fig.last_color, dtype=float), (1, 0, 0, 128 / 255 if channels == 4 else 1)
        )


def test_image_color_uses_the_final_pixel_alpha() -> None:
    """An alpha array is sliced consistently with the selected image pixel."""
    with FFig(show=False) as fig:
        fig.imshow([[0, 1], [2, 3]], cmap="gray", alpha=np.array([[1, 1], [1, 0.25]]))
        np.testing.assert_allclose(np.asarray(fig.last_color, dtype=float), (1, 1, 1, 0.25))


@pytest.mark.parametrize("alpha", [0.5, np.array([[1.0, 0.5]])])
def test_rgba_image_combines_pixel_and_artist_alpha(
    alpha: float | npt.NDArray[np.float64],
) -> None:
    """RGBA pixel opacity is multiplied by the image's scalar or per-pixel opacity."""
    with FFig(show=False) as fig:
        fig.imshow(np.array([[[0.0, 1, 0, 1], [1, 0, 0, 0.5]]]), alpha=alpha)
        np.testing.assert_allclose(np.asarray(fig.last_color, dtype=float), (1, 0, 0, 0.25))


@pytest.mark.parametrize("method", ["scatter", "imshow"])
def test_returned_color_does_not_modify_the_dataset(method: str) -> None:
    """Changing a returned RGBA array cannot edit the plotted dataset."""
    with FFig(show=False) as fig:
        if method == "scatter":
            read_data = fig.scatter([0, 1], [1, 0], c=["green", "red"]).get_facecolor
        else:
            read_data = fig.imshow(np.array([[[0.0, 1, 0, 1], [1, 0, 0, 1]]])).get_array
        color = np.asarray(fig.last_color)
        color[:] = 0
        data = read_data()
        assert data is not None
        np.testing.assert_allclose(np.asarray(data, dtype=float).reshape(-1, 4)[-1], (1, 0, 0, 1))
