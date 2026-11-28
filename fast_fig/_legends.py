# Copyright (c) 2023 Fabian Stutzki
"""Dataset selection for persistent legend relabeling."""

from __future__ import annotations

from typing import TYPE_CHECKING

from matplotlib.artist import Artist
from matplotlib.container import Container
from matplotlib.legend import Legend

if TYPE_CHECKING:
    from collections.abc import Sequence

    from matplotlib.axes import Axes

type LegendHandle = Artist | Container


def relabel(axis: Axes, labels: str | Sequence[str]) -> None:
    """Rename supported datasets in native legend order, including unlabeled ones."""
    data_artists = {*axis.lines, *axis.patches, *axis.collections, *axis.texts}
    candidates: list[LegendHandle] = [
        artist for artist in axis.get_children() if artist in data_artists
    ]
    candidates.extend(axis.containers)
    handlers = Legend.get_default_handler_map()
    handles = [
        handle
        for handle in candidates
        if handle.get_label() != "_nolegend_"
        and Legend.get_legend_handler(handlers, handle) is not None
    ]
    names = [labels] if isinstance(labels, str) else list(labels)
    if len(names) != len(handles):
        msg = f"Expected {len(handles)} legend labels, got {len(names)}"
        raise ValueError(msg)
    for handle, name in zip(handles, names, strict=True):
        handle.set_label(name)
