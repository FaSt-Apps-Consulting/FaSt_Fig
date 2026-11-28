# Copyright (c) 2026 Fabian Stutzki
"""Resolve independent color values without whole-image RGBA conversions."""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Final, assert_never

import numpy as np
from matplotlib.collections import Collection
from matplotlib.image import AxesImage
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

if TYPE_CHECKING:
    import numpy.typing as npt

type ColorArtist = Line2D | Collection | Patch | AxesImage

_RGBA_CHANNELS: Final = 4
_SCALAR_IMAGE_NDIM: Final = 2


def _image_color(image: AxesImage) -> npt.NDArray[np.float64] | None:
    """Map one pixel with global normalization, including its effective image opacity."""
    data = image.get_array()
    if data is None or data.size == 0:
        return None
    if data.ndim == _SCALAR_IMAGE_NDIM and (image.norm.vmin is None or image.norm.vmax is None):
        image.autoscale_None()
    color = (
        np.asarray(image.to_rgba(data[-1:, -1:]), dtype=float)
        .reshape(-1, _RGBA_CHANNELS)[-1]
        .copy()
    )
    alpha = image.get_alpha()
    if alpha is not None:
        color[-1] *= float(np.asarray(alpha).flat[-1])
    return color


def artist_color(artist: ColorArtist) -> npt.ArrayLike | None:
    """Return an independent color value using the artist's native mapping."""
    match artist:
        case Line2D():
            return deepcopy(artist.get_color())
        case Collection():
            artist.update_scalarmappable()
            colors = np.asarray(artist.get_facecolor(), dtype=float)
            if len(colors) == 0:
                colors = np.asarray(artist.get_edgecolor(), dtype=float)
            if len(colors) > 0:
                return colors.reshape(-1, _RGBA_CHANNELS)[-1].copy()
            return None
        case Patch():
            face = np.array(artist.get_facecolor(), dtype=float, copy=True)
            return face if artist.get_fill() and face[-1] > 0 else artist.get_edgecolor()
        case AxesImage():
            return _image_color(artist)
        case unreachable:
            assert_never(unreachable)
