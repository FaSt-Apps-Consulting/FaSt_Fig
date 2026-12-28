# Copyright (c) 2026 Fabian Stutzki
"""Shared palette normalization and cycle validation without artist tracking."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import numpy as np
from matplotlib import colormaps
from matplotlib.colors import to_rgba
from matplotlib.rcsetup import cycler

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    import numpy.typing as npt
    from cycler import Cycler

_BYTE_MAX: Final = 255
_RGBA_CHANNELS: Final = 4


class ColorValidationError(ValueError):
    """A palette or cycle configuration cannot produce valid colors."""


def normalize_palette(colors: Mapping[str, object]) -> dict[str, npt.NDArray[np.float64]]:
    """Copy and normalize RGB/RGBA components at the palette input boundary."""
    palette: dict[str, npt.NDArray[np.float64]] = {}
    for name, value in colors.items():
        try:
            if isinstance(value, str):
                normalized = np.asarray(to_rgba(value), dtype=float)
            else:
                normalized = np.array(value, dtype=float, copy=True)
                if (
                    normalized.ndim != 1
                    or normalized.size not in (3, 4)
                    or not np.isfinite(normalized).all()
                ):
                    msg = "expected finite RGB or RGBA components"
                    raise ColorValidationError(msg)
                if np.any(normalized < 0) or np.any(normalized > _BYTE_MAX):
                    msg = "components must be between 0 and 255"
                    raise ColorValidationError(msg)
                scale = np.ones(normalized.size)
                if np.max(normalized[:3]) > 1:
                    scale[:3] = _BYTE_MAX
                if normalized.size == _RGBA_CHANNELS and normalized[3] > 1:
                    scale[3] = _BYTE_MAX
                normalized = normalized / scale
                to_rgba(normalized)
        except (ValueError, TypeError, OverflowError) as error:
            msg = f"Invalid colors entry {name!r} ({value!r}): {error}"
            raise ColorValidationError(msg) from error
        palette[name] = normalized
    return palette


def colormap_name(value: object) -> str:
    """Require the name of a registered Matplotlib colormap."""
    if not isinstance(value, str):
        msg = f"colormap must be a string, got {value!r}"
        raise TypeError(msg)
    if value not in colormaps:
        msg = f"Unknown colormap {value!r}; see matplotlib.colormaps for available names"
        raise ColorValidationError(msg)
    return str(value)


def linestyle_cycle(styles: Sequence[str]) -> Cycler:
    """Build a style cycle using Matplotlib's validator and aliases."""
    return cycler(linestyle=list(styles))


def missing_cycle_colors(palette: Mapping[str, object], names: Sequence[str]) -> tuple[str, ...]:
    """Find cycle entries that do not name a color in the given palette."""
    return tuple(name for name in names if name not in palette)
