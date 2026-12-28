# Copyright (c) 2026 Fabian Stutzki
"""Own a figure's subplot axes, selection, spacing, and automatic colorbars."""

from __future__ import annotations

from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary, ref

import numpy as np
import numpy.typing as npt
from matplotlib.axes import Axes

from ._mappables import remove_auto_colorbar
from ._options import grid_integer

if TYPE_CHECKING:
    from collections.abc import Callable
    from weakref import ReferenceType

    from cycler import Cycler
    from matplotlib.cbook import CallbackRegistry
    from matplotlib.colorbar import Colorbar
    from matplotlib.figure import Figure

    from ._options import GridOptions


type AxisGrid = Axes | npt.NDArray[np.object_]


class SubplotGrid:
    """Single owner of everything that must change together when subplots are rebuilt."""

    layout: AxisGrid
    axes: tuple[Axes, ...]
    nrows: int
    ncols: int
    index: int

    def __init__(self, figure: Figure) -> None:
        """Manage the given figure; replace() creates the first grid."""
        self._figure = figure
        self._options: GridOptions = {}
        self._colorbars: WeakKeyDictionary[Axes, list[ReferenceType[Colorbar]]] = (
            WeakKeyDictionary()
        )

    @property
    def current(self) -> Axes:
        """Return the axes used by subsequent plotting calls."""
        return self._current

    @current.setter
    def current(self, axis: Axes) -> None:
        """Use any axes of this figure, such as a twin; subplots also update the index."""
        if not isinstance(axis, Axes):
            msg = f"Expected Matplotlib axes, got {axis!r}"
            raise TypeError(msg)
        if axis not in self._figure.axes:
            msg = "The axes do not belong to this figure"
            raise ValueError(msg)
        self._current = axis
        if axis in self.axes:
            self.index = self.axes.index(axis)

    def select(self, index: int | None) -> None:
        """Select a subplot by its wrapping row-wise index, or advance to the next one."""
        wanted = self.index + 1 if index is None else grid_integer(index, "index")
        self.index = wanted % len(self.axes)
        self._current = self.axes[self.index]

    def replace(
        self,
        dimensions: tuple[int, int],
        options: GridOptions,
        *,
        cycle: Cycler,
        clear_figure: Callable[[], None],
    ) -> None:
        """Publish the new axes and selection only after native replacement succeeded."""
        self.layout = _replace_axes(
            self._figure, dimensions, options, cycle=cycle, clear_figure=clear_figure
        )
        self.axes = tuple(self._figure.axes)
        self.nrows, self.ncols = map(int, dimensions)
        self._options = options
        self._colorbars.clear()
        self.select(options.get("isubplot", 0))
        self._figure.sca(self._current)

    def rebuild(self, *, cycle: Cycler, clear_figure: Callable[[], None]) -> None:
        """Recreate the same grid with its selection, sharing, and spacing."""
        options: GridOptions = {**self._options, "isubplot": self.index}
        self.replace((self.nrows, self.ncols), options, cycle=cycle, clear_figure=clear_figure)

    def apply_spacing(self) -> None:
        """Restore explicitly configured spacing after a layout pass."""
        hspace, wspace = self._options.get("hspace"), self._options.get("wspace")
        if hspace is not None and self.nrows > 1:
            self._figure.subplots_adjust(hspace=hspace)
        if wspace is not None and self.ncols > 1:
            self._figure.subplots_adjust(wspace=wspace)

    def add_colorbar(self, axis: Axes, colorbar: Colorbar) -> None:
        """Remember an automatically placed colorbar without keeping it alive."""
        self._colorbars.setdefault(axis, []).append(ref(colorbar))

    def remove_colorbars(self, axis: Axes) -> None:
        """Remove the automatically placed colorbars that still belong to the axes."""
        for reference in reversed(self._colorbars.pop(axis, [])):
            colorbar = reference()
            if colorbar is not None and colorbar.ax in self._figure.axes:
                remove_auto_colorbar(colorbar, axis, self._figure)


def _replace_axes(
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
