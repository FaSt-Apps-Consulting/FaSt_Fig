# Copyright (c) 2023 Fabian Stutzki
"""FFig simplifies handling of matplotlib figures.

```python
from fast_fig import FFig

with FFig("l", nrows=2, sharex=True) as fig:  # Large template, 2 rows sharing x-axis
    fig.plot([1, 2, 3], label="First")  # Plot in first axis/subplot
    fig.set_title("First plot")
    fig.next_axis()  # Switch to second axis/subplot
    fig.plot([0, 1, 2], [0, 1, 4], label="Second")  # Plot with x,y data
    fig.legend()
    fig.grid()
    fig.set_xlabel("X values")
    fig.save("plot.png", "pdf")  # Save as PNG and PDF
```

Methods not defined here are forwarded to the current axes, then to the figure.

@author: fstutzki
"""

from __future__ import annotations

# %%
__author__ = "Fabian Stutzki"
__email__ = "fast@fast-apps.de"


import logging
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Final, Self, Unpack

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt

from ._colors import AXES_PLOT_METHODS, ColorManager
from ._display import create_figure, register_figure, show_figure
from ._export import export_figure
from ._grid import SubplotGrid
from ._legends import LegendHandle, relabel
from ._limits import set_limits
from ._migration import removal_message
from ._options import (
    template_overrides,
    validate_figure_options,
    validate_grid_options,
)
from ._palette import colormap_name
from ._plot_input import DataLike, normalize_plot_input, normalize_step_input
from ._preset_model import resolve_template
from ._style import AXES_STYLE_METHODS, FIGURE_STYLE_METHODS, scoped, with_style
from .fig_presets import FigPresets

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping, MutableMapping, Sequence
    from types import TracebackType
    from typing import Literal

    from matplotlib.axes import Axes
    from matplotlib.cm import ScalarMappable
    from matplotlib.collections import PolyCollection, QuadMesh
    from matplotlib.colorbar import Colorbar
    from matplotlib.colors import Colormap, Normalize
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D

    from ._colors import PlotResult, _PlotMethod
    from ._options import FigureOptions, GridOptions, WatermarkOptions
    from ._plot_input import LineInput, LineOption, NormalizedPlot


_LOGGER: Final = logging.getLogger(__name__)

type _SurfaceOption = DataLike | Colormap | Normalize | None


# %%
class FFig:
    """A Matplotlib figure with templates, a subplot grid, and smart defaults.

    Native objects remain accessible:

    - fig.ax: Axes used by plotting calls
    - fig.axes: All subplots in row-wise order
    - fig.lines: Lines of the latest line plot on fig.ax
    - fig.figure: Figure instance

    Example:
    -------
    >>> with FFig("m") as fig:
    ...     fig.plot([0, 1, 2, 3, 4], [0, 1, 1, 2, 3])
    ...     fig.save("test.png")

    """

    def __enter__(self) -> Self:
        """Return the figure for use in a with block."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Close the figure; exceptions from the with block propagate."""
        self.close()

    def __repr__(self: FFig) -> str:
        """Return a string representation of the FFig instance."""
        return (
            f"FFig(template='{self._template}', nrows={self._grid.nrows}, "
            f"ncols={self._grid.ncols}, index={self._grid.index})"
        )

    def __str__(self: FFig) -> str:
        """Return a user-friendly string representation of the FFig instance."""
        return (
            f"FFig figure with {self._grid.nrows}x{self._grid.ncols} subplots "
            f"(current index: {self._grid.index})"
        )

    def __init__(
        self: FFig,
        template: str = "m",
        nrows: int = 1,
        ncols: int = 1,
        title: str | None = None,
        **kwargs: Unpack[FigureOptions],
    ) -> None:
        """Create a figure with a grid of subplots.

        Parameters
        ----------
        template : str, optional
            Style and size: "m" (default), "s", "l", "ol" (one-line), "oe"
            (one-equation), "square", or a name defined in presets.
        nrows, ncols : int, optional
            Number of subplot rows and columns, by default 1.
        title : str | None, optional
            Title of a single axis, or suptitle of several. A later
            set_title() or suptitle() call replaces it.
        **kwargs
            - show : Display the figure in save(), by default True. False keeps
              the figure hidden, also from pyplot and notebooks, until show()
              or save(show=True) displays it.
            - block : Wait in save() and show() until all windows are closed,
              by default False. Has no effect together with show=False.
            - isubplot : Index of the initially selected subplot, by default 0.
            - sharex, sharey, wspace, hspace : See subplot().
            - presets : FigPresets configuration, by default the built-in one.
            - width, height : Figure size in cm.
            - fontfamily, fontsize, linewidth : Text and line defaults.
            - colormap : Name of the default colormap.

            Size, style, and colormap arguments override the presets.

        Examples
        --------
        >>> fig = FFig("l", nrows=2, sharex=True)
        >>> fig = FFig("s", presets=FigPresets.from_json("my_presets.json"))

        """
        validate_figure_options(kwargs, (nrows, ncols), title)
        if not isinstance(template, str):
            msg = f"template must be a string, got {template!r}"
            raise TypeError(msg)
        self._template = template.lower()

        config = kwargs.get("presets")
        if config is None:
            config = FigPresets()
        if not isinstance(config, FigPresets):
            msg = (
                "presets must be a FigPresets instance or None; wrap mappings in FigPresets(...) "
                "or load paths with FigPresets.from_json(...) or FigPresets.from_yaml(...)"
            )
            raise TypeError(msg)
        self._presets = config
        templates = config.templates
        if self._template not in templates:
            available = ", ".join(sorted(templates))
            msg = f"Unknown template {template!r}; available templates: {available}"
            raise ValueError(msg)
        settings = resolve_template(templates[self._template], template_overrides(kwargs))

        colormap = kwargs.get("colormap")

        self._style = mpl.RcParams(
            {
                "font.size": settings.fontsize,
                "font.family": settings.fontfamily,
                "lines.linewidth": settings.linewidth,
                "image.cmap": config.colormap if colormap is None else colormap_name(colormap),
            }
        )

        self._color_manager = ColorManager(config.colors, config.color_seq, config.linestyle_seq)

        # Store global variables
        self._title = title
        self._show = kwargs.get("show", True)
        # A figure that is not displayed by default must never stall a batch run.
        self._block = self._show and kwargs.get("block", False)
        self._closed = False

        with ExitStack() as rollback:
            with mpl.rc_context(self._style):
                self._figure = create_figure(
                    (settings.width / 2.54, settings.height / 2.54), hidden=not self._show
                )
                rollback.callback(plt.close, self.figure)
            self._grid = SubplotGrid(self.figure)
            self.subplot(
                nrows=nrows,
                ncols=ncols,
                index=kwargs.get("isubplot", 0),
                sharex=kwargs.get("sharex", False),
                sharey=kwargs.get("sharey", False),
                wspace=kwargs.get("wspace"),
                hspace=kwargs.get("hspace"),
            )
            rollback.pop_all()

    @property
    def presets(self) -> FigPresets:
        """Return the immutable source configuration, not the figure's runtime style."""
        return self._presets

    def __getattr__(self: FFig, item: str):  # noqa: ANN204
        """Forward axes, then figure attributes; use native handles for static typing."""
        if (message := removal_message(item)) is not None:
            raise AttributeError(message)
        # copy and pickle probe instances whose handles do not exist yet.
        if not {"_grid", "_figure"} <= vars(self).keys():
            msg = f"{type(self).__name__!r} object has no attribute {item!r}"
            raise AttributeError(msg)

        # Check attributes of ax
        if hasattr(self.ax, item):
            attribute = getattr(self.ax, item)
            if callable(attribute):
                tracks_plot = item in AXES_PLOT_METHODS
                if tracks_plot:
                    attribute = self._color_manager.track_plot(self.ax, attribute)
                if tracks_plot or item in AXES_STYLE_METHODS:
                    attribute = scoped(attribute, self._style)
            return attribute

        # Check attributes of figure
        if hasattr(self.figure, item):
            attribute = getattr(self.figure, item)
            if callable(attribute) and item in FIGURE_STYLE_METHODS:
                return scoped(attribute, self._style)
            return attribute

        msg = f"'{item}' cannot be processed as axis or figure property.'"
        raise AttributeError(msg)

    def __setattr__(self, name: str, value: object) -> None:
        """Reject names that would otherwise be stored without any effect."""
        if not name.startswith("_") and not hasattr(type(self), name):
            message = removal_message(name)
            if message is None:
                hint = f"; use set_{name}(...)" if hasattr(self.ax, f"set_{name}") else ""
                message = f"FFig has no attribute {name!r} to set{hint}"
            raise AttributeError(message)
        super().__setattr__(name, value)

    def __dir__(self) -> list[str]:
        """Include forwarded Matplotlib names for interactive completion."""
        forwarded = {*dir(self.ax), *dir(self.figure)}
        return sorted({*super().__dir__(), *(name for name in forwarded if name[0] != "_")})

    @property
    def template(self) -> str:
        """Return the lowercase name of the template used for this figure."""
        return self._template

    @property
    def figure(self) -> Figure:
        """Return the native figure."""
        return self._figure

    @property
    def ax(self) -> Axes:
        """Return the axes used by subsequent plotting and styling calls."""
        return self._grid.current

    @ax.setter
    def ax(self, axis: Axes) -> None:
        """Draw on other axes of this figure, such as those returned by twinx()."""
        self._grid.current = axis

    @property
    def axes(self) -> tuple[Axes, ...]:
        """Return all subplots in the order used by set_current_axis()."""
        return self._grid.axes

    @property
    def nrows(self) -> int:
        """Return the number of subplot rows."""
        return self._grid.nrows

    @property
    def ncols(self) -> int:
        """Return the number of subplot columns."""
        return self._grid.ncols

    @property
    def index(self) -> int:
        """Return the zero-based, row-wise index of the selected subplot."""
        return self._grid.index

    @property
    def lines(self) -> list[Line2D]:
        """Return the remaining lines of the latest line plot on the current axes."""
        return self._color_manager.latest_lines(self.ax)

    @property
    def title(self) -> str | None:
        """Return the figure title, which is restored when the figure is cleared."""
        return self._title

    @title.setter
    def title(self, title: str | None) -> None:
        """Replace the displayed figure title; None removes it."""
        self._title = title
        self._apply_title(title or "")

    @property
    def colors(self) -> MutableMapping[str, npt.NDArray[np.float64]]:
        """Return the mutable, normalized palette owned by this figure."""
        return self._color_manager.palette

    @colors.setter
    def colors(self, colors: Mapping[str, npt.ArrayLike]) -> None:
        """Validate a replacement palette without changing the active cycle."""
        self._color_manager.set_palette(colors)

    @property
    def last_color(self) -> npt.ArrayLike:
        """Return the last primary dataset color on the currently selected subplot."""
        if self.ax not in self.figure.axes:
            msg = "No plot exists yet to get color on this subplot"
            raise ValueError(msg)
        return self._color_manager.last_color(self.ax)

    def set_current_axis(self: FFig, index: int | None = None) -> None:
        """Select the existing subplot used by subsequent plotting and styling calls.

        Parameters
        ----------
        index : int | None, optional
            Zero-based index, ordered left to right across each row. For a grid
            with two rows and three columns, index 3 selects the bottom-left
            subplot. Indices wrap around the grid; -1 selects the last subplot.
            Omitting the index advances to the next subplot, like next_axis().

        Notes
        -----
        Selecting an axis preserves the grid and existing artists. Use subplot()
        with nrows or ncols to create a new grid instead.

        Examples
        --------
        >>> fig = FFig(nrows=2, ncols=3, show=False)
        >>> fig.set_current_axis(3)  # Select the fourth subplot
        >>> fig.close()

        """
        self._grid.select(index)

    def next_axis(self: FFig) -> None:
        """Iterate current axis to next subplot."""
        self.set_current_axis(index=None)

    def subplot(  # noqa: PLR0913
        self: FFig,
        *args: int,
        nrows: int | None = None,
        ncols: int | None = None,
        index: int | None = None,
        wspace: float | None = None,
        hspace: float | None = None,
        sharex: bool | Literal["none", "all", "row", "col"] = False,
        sharey: bool | Literal["none", "all", "row", "col"] = False,
    ) -> None:
        """Create a new subplot grid and select one of its subplots.

        This clears existing plots. Use set_current_axis() or next_axis() to
        select a subplot of the current grid. Invalid requests leave the current
        grid and its plots intact.

        Parameters
        ----------
        *args : int
            Either (nrows, ncols) or (nrows, ncols, index).
        nrows, ncols : int | None, optional
            Grid dimensions; an omitted one defaults to 1.
        index : int | None, optional
            Zero-based, row-wise index of the subplot to select, by default 0.
        wspace, hspace : float | None, optional
            Horizontal and vertical space between subplots.
        sharex, sharey : bool | {'none', 'all', 'row', 'col'}, optional
            Share axes between all subplots, or within rows or columns.

        Examples
        --------
        >>> fig.subplot(2, 2, 1)  # Create 2x2 grid and select index 1
        >>> fig.subplot(nrows=2, sharex=True)

        """
        if len(args) == 2:  # noqa: PLR2004
            nrows, ncols = args
        elif len(args) == 3:  # noqa: PLR2004
            nrows, ncols, index = args
        elif len(args) > 3:  # noqa: PLR2004
            msg = "Invalid arguments for subplot"
            raise ValueError(msg)

        if nrows is None and ncols is None:
            wanted = args[0] if args else index
            replacement = "next_axis()" if wanted is None else f"set_current_axis({wanted!r})"
            msg = f"subplot() creates a new grid; use {replacement} to select a subplot"
            raise TypeError(msg)

        dimensions = (1 if nrows is None else nrows, 1 if ncols is None else ncols)
        options: GridOptions = {
            "isubplot": 0 if index is None else index,
            "sharex": sharex,
            "sharey": sharey,
            "wspace": wspace,
            "hspace": hspace,
        }
        validate_grid_options(options, dimensions)
        with self._replacing_grid():
            self._grid.replace(
                dimensions,
                options,
                cycle=self._color_manager.configured_cycle,
                clear_figure=self.figure.clf,
            )

    @contextmanager
    def _replacing_grid(self) -> Generator[None]:
        """Style a grid replacement, then reset the state derived from the old axes."""
        with mpl.rc_context(self._style):
            yield
            self._color_manager.reset()
            self._color_manager.apply(self._grid.axes)
            if self._title is not None:
                self._apply_title(self._title)

    def _track_native_plot[T: PlotResult](self, method: _PlotMethod[..., T]) -> Callable[..., T]:
        """Retain artist types at the boundary for open Matplotlib arguments."""
        return self._color_manager.track_plot(self.ax, method)

    @with_style
    def plot(
        self: FFig,
        *args: LineInput,
        **kwargs: LineOption,
    ) -> list[Line2D]:
        """Generate a line plot.

        Parameters
        ----------
        *args
            With one dataset (and an optional format string), vectors including
            single-row and single-column arrays supply y. For other 2D arrays,
            the first column supplies x and the rest supply y. DataFrames use
            their index for x and column names for labels. Draw a sample
            plot if no positional arguments or ``data=`` keyword are supplied.
            Explicit x/y and format groups follow Matplotlib, except that
            ``plot(x, [y1, y2], fmt)`` treats the nested list as separate y
            datasets when each matches the shape of x.
        **kwargs
            Forwarded to Matplotlib. ``data=`` is reserved for named data
            lookup, e.g. ``plot("x", "y", data=mapping)``. Pass y-values
            positionally, not as ``data=values``.

        Returns
        -------
        list[Line2D]
            List of line objects representing the plotted data

        """
        return self._plot_lines(self.ax.plot, normalize_plot_input(args, kwargs))

    @with_style
    def semilogx(
        self: FFig,
        *args: LineInput,
        **kwargs: LineOption,
    ) -> list[Line2D]:
        """Create a line plot with a logarithmic x-axis; accepts the same input as plot()."""
        return self._plot_lines(self.ax.semilogx, normalize_plot_input(args, kwargs))

    @with_style
    def semilogy(
        self: FFig,
        *args: LineInput,
        **kwargs: LineOption,
    ) -> list[Line2D]:
        """Create a line plot with a logarithmic y-axis; accepts the same input as plot()."""
        return self._plot_lines(self.ax.semilogy, normalize_plot_input(args, kwargs))

    @with_style
    def loglog(self, *args: LineInput, **kwargs: LineOption) -> list[Line2D]:
        """Create a line plot with two logarithmic axes; accepts the same input as plot()."""
        return self._plot_lines(self.ax.loglog, normalize_plot_input(args, kwargs))

    @with_style
    def step(self, *args: LineInput, **kwargs: LineOption) -> list[Line2D]:
        """Create a step plot.

        A single dataset (and an optional format string) follows the input
        rules of plot(). Explicit x and y values follow Matplotlib.

        Example:
        -------
        >>> fig.step([1, 3, 2], where="mid")

        """
        return self._plot_lines(self.ax.step, normalize_step_input(args, kwargs))

    def _plot_lines(
        self,
        method: _PlotMethod[..., list[Line2D]],
        normalized: NormalizedPlot,
    ) -> list[Line2D]:
        calls, xlabel = normalized
        tracked = self._color_manager.track_plot(self.ax, method)
        lines: list[Line2D] = []
        for native_args, native_options in calls:
            lines.extend(tracked(*native_args, **native_options))
        if xlabel is not None:
            self.set_xlabel(xlabel)
        self._color_manager.record_lines(self.ax, lines)
        return lines

    @with_style
    def fill_between(
        self: FFig,
        *args: DataLike,
        color: DataLike | None = None,
        alpha: float = 0.1,
        linewidth: float = 0,
        **kwargs: DataLike,
    ) -> PolyCollection:
        """Fill the area between two curves with a translucent color.

        The default color is the last plot color, or the next cycle color on an
        empty subplot. Other arguments follow ``Axes.fill_between``.

        Example:
        -------
        >>> fig.plot(x, y)
        >>> fig.fill_between(x, y - 0.1, y + 0.1)

        """
        if color is None:
            try:
                color = self.last_color
            except ValueError:
                color = self.get_next_color()
        return self._track_native_plot(self.ax.fill_between)(
            *args,
            color=color,
            alpha=alpha,
            linewidth=linewidth,
            **kwargs,
        )

    def get_next_color(self) -> npt.ArrayLike:
        """Return and consume the next color of the current axes' line cycle.

        This changes neither the separate fill/scatter cycle nor last_color.

        """
        return self._color_manager.get_next_color(self.ax)

    @with_style
    def pcolor(
        self: FFig,
        *args: DataLike,
        **kwargs: _SurfaceOption,
    ) -> QuadMesh:
        """Create a pseudocolor plot of a 2D array.

        Uses the faster ``Axes.pcolormesh`` and accepts its arguments. The
        default colormap comes from the figure's configuration.

        Example:
        -------
        >>> fig.pcolor(z)
        >>> fig.colorbar(label="Values")

        """
        return self._track_native_plot(self.ax.pcolormesh)(*args, **kwargs)

    @with_style
    def pcolor_log(
        self: FFig,
        *args: DataLike,
        vmin: float | None = None,
        vmax: float | None = None,
        **kwargs: _SurfaceOption,
    ) -> QuadMesh:
        """Create a pseudocolor plot with logarithmic color scaling.

        Arguments follow pcolor(); vmin and vmax default to the data range. Any
        ``norm`` is replaced by the logarithmic one.

        """
        kwargs.pop("norm", None)
        norm = mpl.colors.LogNorm(vmin=vmin, vmax=vmax)
        return self._track_native_plot(self.ax.pcolormesh)(*args, norm=norm, **kwargs)

    @with_style
    def pcolor_square(
        self: FFig,
        *args: DataLike,
        **kwargs: _SurfaceOption,
    ) -> QuadMesh:
        """Create a pseudocolor plot with equal aspect ratio and hidden axes; see pcolor()."""
        surface = self._track_native_plot(self.ax.pcolormesh)(*args, **kwargs)
        self.ax.axis("off")
        self.ax.set_aspect("equal")
        self.ax.xaxis.set_ticks([])
        self.ax.yaxis.set_ticks([])
        return surface

    @with_style
    def colorbar(
        self: FFig,
        cax: Axes | None = None,
        *,
        mappable: ScalarMappable | None = None,
        use_gridspec: bool = True,
        **kwargs: float | str | bool,
    ) -> Colorbar:
        """Add a colorbar for the latest color-mapped plot on the current axes.

        Parameters
        ----------
        cax : Axes | None, optional
            Axes for the colorbar, otherwise created beside the current subplot.
        mappable : ScalarMappable | None, optional
            Explicit source, which must be attached to the current axes.
        use_gridspec : bool, optional
            Place an automatically created colorbar using the subplot's gridspec.
        **kwargs : float | str | bool
            Forwarded to ``Figure.colorbar``, e.g. ``label`` or ``orientation``.

        Raises
        ------
        ValueError
            If there is no attached source on the current axes.

        """
        axis = self.ax
        source = (
            self._color_manager.resolve_mappable(axis, mappable)
            if axis in self.figure.axes
            else None
        )
        if source is None:
            msg = "No live mappable is available on the current subplot for a colorbar"
            raise ValueError(msg)
        colorbar = self.figure.colorbar(
            source, cax=cax, ax=axis, use_gridspec=use_gridspec, **kwargs
        )
        if cax is None:
            self._grid.add_colorbar(axis, colorbar)
        return colorbar

    def grid(
        self: FFig,
        visible: Literal[True, False] | None = None,
        which: Literal["major", "minor", "both"] = "major",
        axis: Literal["both", "x", "y"] = "both",
        *,
        color: str = "grey",
        alpha: float = 0.2,
        **kwargs: int | str | bool,
    ) -> None:
        """Add a translucent grid; other arguments follow ``Axes.grid``.

        Example:
        -------
        >>> fig.grid(alpha=0.3, linestyle="--")

        """
        self.ax.grid(visible, which, axis, color=color, alpha=alpha, **kwargs)

    def set_xlim(self: FFig, xmin: npt.ArrayLike = np.inf, xmax: float = -np.inf) -> None:
        """Set finite x bounds or tightly fit current data when called without bounds.

        A two-element sequence supplies both bounds. Nonfinite explicit bounds
        leave that edge unchanged; equal bounds leave the view unchanged.
        Automatic fitting refreshes live artists, includes shared axes, preserves
        inversion, and enables x autoscaling with zero margin. Configure padding
        afterward with ``margins(x=...)``. Invalid bounds raise TypeError or ValueError.
        """
        set_limits(self.ax, "x", (xmin, xmax))

    def set_ylim(self: FFig, ymin: npt.ArrayLike = np.inf, ymax: float = -np.inf) -> None:
        """Set finite y bounds or tightly fit current data when called without bounds.

        Accepts the same bound forms as set_xlim(). Automatic fitting enables
        y autoscaling with zero margin; ``margins(y=...)`` adds padding afterward.
        Empty data preserve the view; constant data use Matplotlib's nonsingular
        expansion. Invalid bounds raise TypeError or ValueError.
        """
        set_limits(self.ax, "y", (ymin, ymax))

    @with_style
    def legend(
        self: FFig,
        *args: Sequence[LegendHandle] | Sequence[str],
        labels: str | Sequence[str] | None = None,
        **kwargs: float | str | bool | Sequence[LegendHandle] | Sequence[str],
    ) -> None:
        """Show a legend of the labeled datasets, or remove it if there are none.

        Parameters
        ----------
        *args : sequence
            Explicit handles or labels with Matplotlib's native semantics.
        labels : str | Sequence[str] | None, optional
            Rename all supported datasets in native legend order, including
            unlabeled ones. The count must match exactly. Together with explicit
            handles, labels only affect the displayed legend.
        **kwargs
            Forwarded to ``Axes.legend``.

        """
        if args or "handles" in kwargs:
            if labels is not None:
                kwargs["labels"] = [labels] if isinstance(labels, str) else labels
            self.ax.legend(*args, **kwargs)
            return
        if labels is not None:
            relabel(self.ax, labels)
        if self.legend_count():
            self.ax.legend(**kwargs)
        elif (legend := self.ax.get_legend()) is not None:
            legend.remove()

    def legend_entries(self) -> tuple[list[LegendHandle], list[str]]:
        """Return the native handles and labels of the current axes' legend entries."""
        handles, labels = self.ax.get_legend_handles_labels()
        # The native list includes containers despite Matplotlib's Artist-only stub.
        return list(handles), labels

    def legend_count(self) -> int:
        """Return the number of legend entries on the current axes."""
        handles, _ = self.legend_entries()
        return len(handles)

    def get_all_labels(self) -> list[str]:
        """Return the legend labels of all subplots in subplot order."""
        return [label for axis in self._grid.axes for label in axis.get_legend_handles_labels()[1]]

    def set_cycle(
        self: FFig,
        colors: Mapping[str, npt.ArrayLike],
        color_seq: Sequence[str],
        linestyle_seq: Sequence[str],
    ) -> None:
        """Reset this figure's axes to the supplied color and linestyle cycle.

        The configuration also applies to future subplot grids. Invalid
        configurations (including any unknown color name) raise TypeError or
        ValueError without changing any axis's cycle or position.

        Parameters
        ----------
        colors : Mapping[str, numpy.typing.ArrayLike]
            Palette with normalized or byte RGB/RGBA values or color strings
        color_seq : Sequence[str]
            Sequence of color names to use from the colors dictionary
        linestyle_seq : Sequence[str]
            Sequence of line styles to use (e.g., ['-', '--', ':', '-.'])

        Example
        -------
        >>> colors = {'blue': [33, 101, 146], 'red': [218, 4, 19]}
        >>> fig.set_cycle(colors, ['blue', 'red'], ['-', '--'])

        """
        config = FigPresets(
            {"colors": colors, "color_seq": color_seq, "linestyle_seq": linestyle_seq}
        )
        self._color_manager.set_cycle(config.colors, config.color_seq, config.linestyle_seq)

    @with_style
    def _apply_title(self, title: str) -> None:
        """Title the only axis, or the whole figure when it has several subplots."""
        if len(self._grid.axes) > 1:
            self.figure.suptitle(title)
        else:
            self._grid.axes[0].set_title(title)

    @with_style
    def set_parameters(self: FFig) -> None:
        """Apply a tight layout, then any configured subplot spacing.

        Called by save() and show(). Layout failures are logged and ignored.

        """
        try:
            self.figure.tight_layout()
        except (ValueError, TypeError):
            _LOGGER.exception("set_parameters(): Tight layout cannot be set!")

        self._grid.apply_spacing()

    def watermark(
        self: FFig,
        img: str | Path,
        xpos: int = 100,
        ypos: int = 100,
        alpha: float = 0.15,
        zorder: float = 1.0,
        **kwargs: Unpack[WatermarkOptions],
    ) -> None:
        """Place a watermark image on the figure.

        Parameters
        ----------
        img : str | Path
            Path to the image file; a missing file raises FileNotFoundError.
        xpos, ypos : int
            Offset in pixels.
        alpha, zorder : float
            Transparency and drawing order.
        **kwargs
            Forwarded to ``Figure.figimage``.

        """
        img_path = Path(img)
        if img_path.is_file():
            img_array = plt.imread(img_path)
            self.figure.figimage(img_array, xpos, ypos, alpha=alpha, zorder=zorder, **kwargs)
        else:
            msg = f"Watermark image not found: {img_path}"
            raise FileNotFoundError(msg)

    def show(self: FFig, *, block: bool | None = None) -> None:
        """Apply the layout and display this figure, even if created with show=False.

        Parameters
        ----------
        block : bool | None, optional
            True waits until all open windows are closed, False returns
            immediately. None inherits the figure's default (False unless set
            at construction).

        Notes
        -----
        Windows close when a script ends or a ``with`` block exits, so end a
        script with ``show(block=True)`` to keep them open. Notebooks display
        figures inline and ignore block.

        Examples
        --------
        >>> fig.show()  # Non-blocking display
        >>> fig.show(block=True)  # Wait until the windows are closed

        """
        block = self._resolve_block(block)
        self.set_parameters()
        self._display(block=block)

    def _display(self, *, block: bool) -> None:
        """Display the figure, first giving a hidden one its window."""
        if not self._closed:
            register_figure(self.figure)
        show_figure(self.figure, block=block)

    def _resolve_block(self, block: bool | None) -> bool:  # noqa: FBT001
        """Validate a per-call override, or inherit the figure's default."""
        if block is not None and not isinstance(block, bool):
            msg = f"block must be a boolean or None, got {block!r}"
            raise TypeError(msg)
        return self._block if block is None else block

    def save(
        self: FFig,
        filename: str | Path | None,
        *args: int | str,
        transparent: bool | None = None,
        show: bool | None = None,
        block: bool | None = None,
        **kwargs: float | str | bool,
    ) -> list[Path]:
        """Save the figure to one or more formats and display it.

        Parameters
        ----------
        filename : str | Path | None
            File to write; missing directories are created. Without a supported
            extension, the whole name is kept and .png is appended ("run_0.5"
            gives "run_0.5.png"). None refreshes the figure without writing.
        *args : int | str
            Additional formats ("pdf" or ".pdf") and a DPI value (default 300).
        transparent : bool | None, optional
            Transparent background; None uses Matplotlib's default.
        show : bool | None, optional
            Whether to display afterwards, overriding the figure's default. None
            inherits it.
        block : bool | None, optional
            Whether displaying waits until all open windows are closed. None
            inherits the figure's default.
        **kwargs : float | str | bool
            Forwarded to ``Figure.savefig``, e.g. ``bbox_inches="tight"``.

        Returns
        -------
        list[Path]
            Written files: the filename's own format first, then the others in
            order without duplicates. The first failure is raised; files written
            before it remain.

        Examples
        --------
        >>> fig.save("plot.png", 600, "pdf")  # PNG and PDF with 600 dpi
        >>> fig.save("plot.png", show=False)  # Export without displaying

        """
        if show is not None and not isinstance(show, bool):
            msg = f"show must be a boolean or None, got {show!r}"
            raise TypeError(msg)
        display = self._show if show is None else show
        block = self._resolve_block(block)

        self.set_parameters()
        saved_files: list[Path] = []
        if filename:
            saved_files = export_figure(
                self.figure, filename, args, transparent=transparent, savefig_options=kwargs
            )

        self.figure.canvas.draw()
        if display:
            self._display(block=block)

        return saved_files

    @with_style
    def cla(self) -> None:
        """Clear only the current subplot, discard its handles, and restart its cycle."""
        axis = self.ax
        self._grid.remove_colorbars(axis)
        axis.cla()
        self._color_manager.reset_axis(axis)
        if self._title is not None and self._grid.axes == (axis,):
            self._apply_title(self._title)

    def clf(self, *args: bool, **kwargs: bool) -> None:
        """Rebuild the figure; forward native ``keep_observers=False`` arguments."""
        self.clear(*args, **kwargs)

    def clear(self: FFig, *args: bool, **kwargs: bool) -> None:
        """Remove all content and recreate the configured subplot grid.

        Selection, sharing, spacing, styles, cycles, and the figure title are
        kept. Arguments are forwarded to ``Figure.clf`` (keep_observers).

        """
        with self._replacing_grid():
            self._grid.rebuild(
                cycle=self._color_manager.configured_cycle,
                clear_figure=lambda: self.figure.clf(*args, **kwargs),
            )

    def close(self: FFig) -> None:
        """Close the window and deregister the figure from pyplot.

        The object remains usable for plotting and exporting. Closing twice has
        no effect. Leaving a with block calls this method.

        """
        plt.close(self.figure)
        self._closed = True


# %%
if __name__ == "__main__":
    fig = FFig()
    fig.plot()
    fig.show()
