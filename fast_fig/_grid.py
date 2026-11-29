# Copyright (c) 2026 Fabian Stutzki
"""Own the Matplotlib lifecycle of a replacement subplot grid."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import numpy.typing as npt
from matplotlib.axes import Axes

if TYPE_CHECKING:
    from collections.abc import Callable

    from cycler import Cycler
    from matplotlib.cbook import CallbackRegistry
    from matplotlib.figure import Figure

    from ._options import GridOptions


type AxisGrid = Axes | npt.NDArray[np.object_]


def replace_grid(
    figure: Figure,
    dimensions: tuple[int, int],
    options: GridOptions,
    *,
    cycle: Cycler,
    clear_figure: Callable[[], None],
) -> AxisGrid:
    """Prepare on the original figure, then clear and reattach the completed grid."""
    spacing = {"wspace": options.get("wspace"), "hspace": options.get("hspace")}
    existing = set(figure.axes)
    current = figure.gca() if existing else None
    # Native add/delaxes signal even for provisional changes. Block just this registry
    # until the original axes and selection are the only ones visible again.
    observers: CallbackRegistry = vars(figure)["_axobservers"]
    with observers.blocked(signal="_axes_change_event"):
        try:
            grid: AxisGrid = figure.subplots(
                nrows=dimensions[0],
                ncols=dimensions[1],
                sharex=options.get("sharex", False),
                sharey=options.get("sharey", False),
                gridspec_kw=spacing,
            )
            axes = tuple(axis for axis in figure.axes if axis not in existing)
            for axis in axes:
                axis.set_prop_cycle(cycle)
            # Keep the native sharing roots; delaxes unlinks the native groups.
            x_roots: tuple[Axes | None, ...] = tuple(vars(axis)["_sharex"] for axis in axes)
            y_roots: tuple[Axes | None, ...] = tuple(vars(axis)["_sharey"] for axis in axes)
        finally:
            for axis in reversed(figure.axes):
                if axis not in existing:
                    figure.delaxes(axis)
            if current is not None and figure.gca() is not current:
                figure.sca(current)

    # Full native clearing retires old artists, super-label handles and observers.
    # Nothing before this point clears an old axis or adjusts figure-wide spacing.
    clear_figure()
    for axis, x_root, y_root in zip(axes, x_roots, y_roots, strict=True):
        if x_root is not None:
            axis.sharex(x_root)
        if y_root is not None:
            axis.sharey(y_root)
        figure.add_axes(axis)
    # After staging, let subplots_adjust and layout engines control spacing as before.
    spec = axes[0].get_gridspec()
    if spec is not None:
        spec.wspace = spec.hspace = None
    figure.subplots_adjust(**spacing)
    return grid
