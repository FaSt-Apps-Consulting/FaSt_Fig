# Copyright (c) 2023 Fabian Stutzki
"""Own palette validation, axis cycles, and plotted color tracking."""

from __future__ import annotations

import logging
from functools import wraps
from typing import TYPE_CHECKING, Final, Protocol
from weakref import WeakSet

import numpy as np
from matplotlib.colors import to_rgba
from matplotlib.rcsetup import cycler

from ._datasets import DatasetHistory, primary_artists

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, MutableMapping, Sequence

    import numpy.typing as npt
    from matplotlib.axes import Axes

    from ._datasets import PlotResult

_BYTE_MAX: Final = 255
_RGBA_CHANNELS: Final = 4

# Only data-artist entry points belong here; font styling is handled separately.
AXES_PLOT_METHODS: Final[frozenset[str]] = frozenset(
    [
        "add_artist",
        "add_collection",
        "add_image",
        "add_line",
        "add_patch",
        "arrow",
        "axhline",
        "axhspan",
        "axline",
        "axvline",
        "axvspan",
        "bar",
        "barh",
        "broken_barh",
        "grouped_bar",
        "errorbar",
        "eventplot",
        "fill",
        "fill_between",
        "fill_betweenx",
        "loglog",
        "plot",
        "plot_date",
        "scatter",
        "semilogx",
        "semilogy",
        "stackplot",
        "stairs",
        "stem",
        "step",
        "hlines",
        "vlines",
        "boxplot",
        "bxp",
        "ecdf",
        "hexbin",
        "hist",
        "hist2d",
        "pie",
        "violin",
        "violinplot",
        "contour",
        "contourf",
        "imshow",
        "matshow",
        "pcolor",
        "pcolorfast",
        "pcolormesh",
        "spy",
        "tricontour",
        "tricontourf",
        "tripcolor",
        "triplot",
        "barbs",
        "quiver",
        "streamplot",
        "acorr",
        "angle_spectrum",
        "cohere",
        "csd",
        "magnitude_spectrum",
        "phase_spectrum",
        "psd",
        "specgram",
        "xcorr",
    ]
)


class _LineColorCycle(Protocol):
    """Describe the native line-cycle interface omitted from Matplotlib's Axes stubs."""

    def get_next_color(self) -> npt.ArrayLike:
        """Advance the native cycle."""
        ...


class _PlotMethod[**P, T](Protocol):
    """Describe a named native plotting method without erasing its call signature."""

    @property
    def __name__(self) -> str:
        """Return the native method name."""
        ...

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> T:
        """Call the native plotting implementation."""
        ...


class ColorValidationError(ValueError):
    """A palette or cycle configuration cannot produce valid colors."""


class ColorManager:
    """Own mutable palette, cycle configuration, and weak artist history for one figure."""

    def __init__(
        self,
        colors: Mapping[str, npt.ArrayLike],
        color_seq: Sequence[str],
        linestyle_seq: Sequence[str],
    ) -> None:
        """Validate the palette and configure a cycle without changing global defaults."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.palette = self._normalize_palette(colors)
        self._axes: WeakSet[Axes] = WeakSet()
        self._datasets = DatasetHistory()
        self.set_cycle(self.palette, color_seq, linestyle_seq)

    @staticmethod
    def _normalize_palette(
        colors: Mapping[str, npt.ArrayLike],
    ) -> MutableMapping[str, npt.NDArray[np.float64]]:
        """Copy and normalize RGB/RGBA components at the palette input boundary."""
        palette: dict[str, npt.NDArray[np.float64]] = {}
        for name, value in colors.items():
            try:
                match value:
                    case str():
                        normalized = np.asarray(to_rgba(value), dtype=float)
                    case _:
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
            except (ValueError, TypeError) as error:
                msg = f"Invalid palette color {name!r}: {error}"
                raise ColorValidationError(msg) from error
            palette[name] = normalized
        return palette

    def set_palette(self, colors: Mapping[str, npt.ArrayLike]) -> None:
        """Replace the exposed palette after validation, leaving the active cycle unchanged."""
        self.palette = self._normalize_palette(colors)

    def set_cycle(
        self,
        colors: Mapping[str, npt.ArrayLike],
        color_seq: Sequence[str],
        linestyle_seq: Sequence[str],
    ) -> None:
        """Validate a cycle before applying it to all managed axes."""
        palette = self._normalize_palette(colors)
        values = [palette[name] for name in color_seq if name in palette]
        if len(values) == 0 or len(linestyle_seq) == 0:
            msg = "A cycle requires at least one known color and one linestyle"
            raise ColorValidationError(msg)
        cycle = cycler(linestyle=list(linestyle_seq)) * cycler(color=values)
        unknown = [name for name in color_seq if name not in palette]
        if unknown:
            self.logger.warning("Ignoring unknown cycle colors: %s", ", ".join(unknown))
        for axis in self._axes:
            axis.set_prop_cycle(cycle)
        self._cycle = cycle

    def apply(self, axes: Iterable[Axes]) -> None:
        """Install the configured cycle on new or cleared axes."""
        for axis in axes:
            axis.set_prop_cycle(self._cycle)
            self._axes.add(axis)

    def reset(self) -> None:
        """Forget cleared plots and axes before rebuilding the figure."""
        self._datasets.clear()
        self._axes.clear()

    def reset_axis(self, axis: Axes) -> None:
        """Forget a cleared subplot's datasets and restart only its configured cycle."""
        self._datasets.clear(axis)
        self.apply((axis,))

    def get_next_color(self, axis: Axes) -> npt.ArrayLike:
        """Advance Matplotlib's line cycle without generating a plotted color."""
        if axis not in self._axes:
            self.apply((axis,))
        line_cycle: _LineColorCycle = vars(axis)["_get_lines"]
        return line_cycle.get_next_color()

    def track_plot[**P, T: PlotResult](
        self, axis: Axes, method: _PlotMethod[P, T]
    ) -> Callable[P, T]:
        """Adapt a delegated plotting method while preserving its result."""

        @wraps(method)
        def tracked(*args: P.args, **kwargs: P.kwargs) -> T:
            if axis not in self._axes:
                self.apply((axis,))
            # These native methods return numeric data unless return_line=True.
            previous = (
                set(axis.get_children()) if method.__name__ in ("psd", "csd", "cohere") else None
            )
            result = method(*args, **kwargs)
            artists = primary_artists(result, method.__name__)
            if not artists and previous is not None:
                artists = [
                    artist
                    for child in axis.get_children()
                    if child not in previous
                    for artist in primary_artists(child)
                ]
            self._datasets.record(axis, artists)
            return result

        return tracked

    def last_color(self, axis: Axes) -> npt.ArrayLike:
        """Return the last remaining primary dataset color on the requested subplot."""
        return self._datasets.last_color(axis)
