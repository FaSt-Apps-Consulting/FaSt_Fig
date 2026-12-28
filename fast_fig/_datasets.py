# Copyright (c) 2026 Fabian Stutzki
"""Identify and track subplot-local datasets and colorbar sources."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Protocol, assert_never, runtime_checkable
from weakref import WeakKeyDictionary, ref

import numpy as np
from matplotlib.artist import Artist
from matplotlib.cm import ScalarMappable
from matplotlib.collections import Collection
from matplotlib.container import BarContainer, Container, ErrorbarContainer, StemContainer
from matplotlib.contour import ContourSet
from matplotlib.image import AxesImage
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.streamplot import StreamplotSet

from ._artist_colors import artist_color
from ._mappables import attached_mappable, track_mappable

if TYPE_CHECKING:
    from collections.abc import Iterable
    from weakref import ReferenceType

    import numpy.typing as npt
    from matplotlib.axes import Axes

    from ._artist_colors import ColorArtist


@runtime_checkable
class _WedgeResult(Protocol):
    """Use the published wedge interface without depending on provisional class names."""

    @property
    def wedges(self) -> Sequence[Patch]:
        """Return the pie's primary wedges."""
        ...


@runtime_checkable
class _GroupedBarResult(Protocol):
    """Describe the public dataset interface of grouped-bar results."""

    @property
    def bar_containers(self) -> Sequence[BarContainer]:
        """Return the containers for individual datasets."""
        ...


type _ContainerResult = (
    BarContainer
    | ErrorbarContainer
    | StemContainer
    | StreamplotSet
    | ContourSet
    | _WedgeResult
    | _GroupedBarResult
)
type PlotResult = (
    Artist
    | Container
    | _ContainerResult
    | Mapping[str, PlotResult]
    | Sequence[PlotResult]
    | npt.NDArray[np.generic]
    | np.generic
    | int
    | float
    | str
    | None
)


def _container_data(result: _ContainerResult) -> PlotResult:
    """Select primary data from native result containers."""
    match result:
        case BarContainer():
            parts = result.patches
        case ErrorbarContainer():
            line, _, bars = result.lines
            parts = line if line is not None else bars
        case StemContainer():
            parts = (
                result.stemlines
                if result.markerline.get_marker() in ("None", "", " ")
                else result.markerline
            )
        case StreamplotSet():
            parts = result.lines
        case _WedgeResult():
            parts = result.wedges
        case _GroupedBarResult():
            parts = result.bar_containers
        case ContourSet():
            # Before Matplotlib 3.8 the returned contour set was not itself an Artist.
            parts = getattr(result, "collections", ())
        case unreachable:
            assert_never(unreachable)
    return parts


def _sequence_artists(values: Iterable[PlotResult]) -> list[ColorArtist]:
    """Flatten nested plot results while leaving numeric arrays untouched."""
    return [artist for value in values for artist in primary_artists(value)]


def _mapping_artists(result: Mapping[str, PlotResult]) -> list[ColorArtist]:
    """Prefer box/violin bodies over their summary lines."""
    for key in ("bodies", "boxes", "medians", "means"):
        if key in result:
            artists = primary_artists(result[key])
            if artists:
                return artists
    return _sequence_artists(result.values())


def primary_artists(result: PlotResult, method_name: str = "") -> list[ColorArtist]:
    """Extract dataset representations without error bars, baselines, or summary overlays."""
    if method_name in ("acorr", "xcorr") and isinstance(result, Sequence):
        return primary_artists(result[2])
    artists: list[ColorArtist] = []
    match result:
        case Line2D() | Collection() | Patch() | AxesImage():
            artists.append(result)
        case (
            BarContainer()
            | ErrorbarContainer()
            | StemContainer()
            | StreamplotSet()
            | ContourSet()
            | _WedgeResult()
            | _GroupedBarResult()
        ):
            artists = primary_artists(_container_data(result))
        case Mapping():
            artists = _mapping_artists(result)
        case np.ndarray() | str() | np.generic() | int() | float() | None | Artist():
            pass
        case Sequence() | Container():
            artists = _sequence_artists(result)
        case unreachable:
            assert_never(unreachable)
    return artists


def _mappables(result: PlotResult) -> Iterable[ScalarMappable]:
    """Find native mappables, including those returned alongside numeric results."""
    match result:
        case ScalarMappable():
            yield result
        case Mapping():
            for value in result.values():
                yield from _mappables(value)
        case str() | np.ndarray():
            return
        case Sequence():
            for value in result:
                yield from _mappables(value)
        case (
            Artist()
            | Container()
            | ContourSet()
            | StreamplotSet()
            | _WedgeResult()
            | _GroupedBarResult()
            | np.generic()
            | int()
            | float()
            | None
        ):
            return
        case unreachable:
            assert_never(unreachable)


class DatasetHistory:
    """Keep weak, independent histories for dataset colors and mappables on each subplot."""

    def __init__(self) -> None:
        """Start without retaining axes or their data."""
        self._artists: WeakKeyDictionary[Axes, list[ReferenceType[ColorArtist]]] = (
            WeakKeyDictionary()
        )
        self._lines: WeakKeyDictionary[Axes, list[ReferenceType[Line2D]]] = WeakKeyDictionary()
        self._mappables: WeakKeyDictionary[Axes, list[ReferenceType[ScalarMappable]]] = (
            WeakKeyDictionary()
        )

    def record_lines(self, axis: Axes, lines: Iterable[Line2D]) -> None:
        """Replace the latest lines, which may stem from several native calls."""
        self._lines[axis] = [ref(line) for line in lines]

    def latest_lines(self, axis: Axes) -> list[Line2D]:
        """Return the latest lines that are still attached to the axes."""
        attached = set(axis.lines)
        return [
            line
            for reference in self._lines.get(axis, ())
            if (line := reference()) is not None and line in attached
        ]

    def record(self, axis: Axes, artists: Iterable[ColorArtist], result: PlotResult) -> None:
        """Record completed plotting results and forget removed or moved artists."""
        history = [
            reference
            for reference in self._artists.get(axis, ())
            if (artist := reference()) is not None and artist.axes is axis
        ]
        history.extend(ref(artist) for artist in artists if artist.axes is axis)
        self._artists[axis] = history

        candidates = tuple(_mappables(result))
        if candidates:
            children = set(axis.get_children())
            live = [
                reference
                for reference in self._mappables.get(axis, ())
                if (mappable := reference()) is not None
                and attached_mappable(mappable, axis, children)
            ]
            live.extend(
                reference
                for candidate in candidates
                if (reference := track_mappable(candidate, axis, children)) is not None
            )
            self._mappables[axis] = live

    def resolve_mappable(
        self, axis: Axes, explicit: ScalarMappable | None
    ) -> ScalarMappable | None:
        """Resolve an explicit source or the most recent still-attached result."""
        children = set(axis.get_children())
        if explicit is not None:
            return explicit if attached_mappable(explicit, axis, children) else None
        for reference in reversed(self._mappables.get(axis, ())):
            if (mappable := reference()) is not None and attached_mappable(
                mappable, axis, children
            ):
                return mappable
        return None

    def clear(self, axis: Axes | None = None) -> None:
        """Forget either one cleared subplot or an entire rebuilt figure."""
        if axis is None:
            self._artists.clear()
            self._lines.clear()
            self._mappables.clear()
        else:
            self._artists.pop(axis, None)
            self._lines.pop(axis, None)
            self._mappables.pop(axis, None)

    def last_color(self, axis: Axes) -> npt.ArrayLike:
        """Resolve the last remaining primary dataset's color on this subplot."""
        attached = set(axis.get_children())
        for reference in reversed(self._artists.get(axis, ())):
            artist = reference()
            if artist is None or artist.axes is not axis or artist not in attached:
                continue
            color = artist_color(artist)
            if color is not None:
                return color
        msg = "No plot exists yet to get color on this subplot"
        raise ValueError(msg)
