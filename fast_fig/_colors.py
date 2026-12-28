# Copyright (c) 2023 Fabian Stutzki
"""Own mutable figure palettes, axis cycles, and plotted color tracking."""

from __future__ import annotations

from functools import wraps
from typing import TYPE_CHECKING, Final, Protocol
from weakref import WeakSet

import numpy as np
from matplotlib.rcsetup import cycler

from ._datasets import DatasetHistory, primary_artists
from ._palette import linestyle_cycle, normalize_palette

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    import numpy.typing as npt
    from cycler import Cycler
    from matplotlib.axes import Axes
    from matplotlib.cm import ScalarMappable
    from matplotlib.lines import Line2D

    from ._datasets import PlotResult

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


class ColorManager:
    """Own mutable palette, cycle configuration, and weak artist history for one figure."""

    def __init__(
        self,
        colors: Mapping[str, tuple[float, ...]],
        color_seq: Sequence[str],
        linestyle_seq: Sequence[str],
    ) -> None:
        """Own a writable copy of the validated palette and configure the initial cycle."""
        self.palette = {name: np.array(color, dtype=float) for name, color in colors.items()}
        self._axes: WeakSet[Axes] = WeakSet()
        self._datasets = DatasetHistory()
        self.set_cycle(colors, color_seq, linestyle_seq)

    @property
    def configured_cycle(self) -> Cycler:
        """Return the cycle configuration without advancing any axis."""
        return self._cycle

    def set_palette(self, colors: Mapping[str, npt.ArrayLike]) -> None:
        """Replace the exposed palette after validation, leaving the active cycle unchanged."""
        self.palette = normalize_palette(colors)

    def set_cycle(
        self,
        colors: Mapping[str, tuple[float, ...]],
        color_seq: Sequence[str],
        linestyle_seq: Sequence[str],
    ) -> None:
        """Build a cycle from validated colors and sequences before installing it."""
        values = [np.array(colors[name], dtype=float) for name in color_seq]
        cycle = linestyle_cycle(linestyle_seq) * cycler(color=values)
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
            self._datasets.record(axis, artists, result)
            return result

        return tracked

    def record_lines(self, axis: Axes, lines: Iterable[Line2D]) -> None:
        """Remember the lines of one complete line-plot call."""
        self._datasets.record_lines(axis, lines)

    def latest_lines(self, axis: Axes) -> list[Line2D]:
        """Return the remaining lines of the latest line-plot call."""
        return self._datasets.latest_lines(axis)

    def last_color(self, axis: Axes) -> npt.ArrayLike:
        """Return the last remaining primary dataset color on the requested subplot."""
        return self._datasets.last_color(axis)

    def resolve_mappable(
        self, axis: Axes, explicit: ScalarMappable | None
    ) -> ScalarMappable | None:
        """Resolve a live colorbar source from the subplot's results or explicit input."""
        return self._datasets.resolve_mappable(axis, explicit)
