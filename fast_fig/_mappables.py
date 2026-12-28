# Copyright (c) 2026 Fabian Stutzki
"""Recognize attached Matplotlib colorbar sources across supported versions."""

from __future__ import annotations

from typing import TYPE_CHECKING
from weakref import ref

from matplotlib.artist import Artist
from matplotlib.cm import ScalarMappable
from matplotlib.contour import ContourSet

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator
    from collections.abc import Set as AbstractSet
    from weakref import ReferenceType

    from matplotlib.axes import Axes
    from matplotlib.collections import Collection
    from matplotlib.colorbar import Colorbar
    from matplotlib.figure import Figure


def attached_mappable(mappable: ScalarMappable, axis: Axes, children: AbstractSet[Artist]) -> bool:
    """Check the native artist, or the attached collections of a legacy contour."""
    if not isinstance(mappable, ScalarMappable):
        return False
    if isinstance(mappable, Artist):
        return mappable.axes is axis and mappable in children
    # Before Matplotlib 3.8, a contour set owned collections but was not itself an Artist.
    return (
        isinstance(mappable, ContourSet)
        and next(_attached_contour_collections(mappable, axis, children), None) is not None
    )


def _attached_contour_collections(
    contour: ContourSet, axis: Axes, children: AbstractSet[Artist]
) -> Iterator[Collection]:
    """Yield attached children of a non-Artist contour set."""
    if contour.axes is axis:
        collections: Iterable[Collection] = getattr(contour, "collections", ())
        yield from (member for member in collections if member.axes is axis and member in children)


def track_mappable(
    mappable: ScalarMappable, axis: Axes, children: AbstractSet[Artist]
) -> ReferenceType[ScalarMappable] | None:
    """Keep history weak, even when legacy contours need a native lifetime owner."""
    if isinstance(mappable, ContourSet) and not isinstance(mappable, Artist):
        attached = tuple(_attached_contour_collections(mappable, axis, children))
        for member in attached:
            # Legacy axes own only these collections, not the contour set. Keep the
            # original set alive with its plot; the cycle is collectible after removal.
            vars(member)["_fast_fig_legacy_contour_owner"] = mappable
        return ref(mappable) if attached else None
    return ref(mappable) if attached_mappable(mappable, axis, children) else None


def remove_auto_colorbar(colorbar: Colorbar, axis: Axes, figure: Figure) -> None:
    """Remove a bar without asking Matplotlib to restore layout on a stale source."""
    mappable = colorbar.mappable
    if attached_mappable(mappable, axis, set(axis.get_children())):
        colorbar.remove()
    else:
        # Native remove restores layout through mappable.axes, which may be gone
        # or may now point to a different subplot. We are about to clear axis.
        figure.delaxes(colorbar.ax)
        if mappable.colorbar is colorbar:
            # Matplotlib sets this callback ID when it attaches the colorbar.
            state = vars(mappable)
            mappable.callbacks.disconnect(state["colorbar_cid"])
            mappable.colorbar = None
            state["colorbar_cid"] = None
