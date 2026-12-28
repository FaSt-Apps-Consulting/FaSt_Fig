# Copyright (c) 2023 Fabian Stutzki
"""FFig simplifies handling of matplotlib figures.

Key features:
- Predefined templates for consistent styling
- Figure instantiation in a class object
- Simplified plotting methods with smart defaults
- Automatic handling of DataFrames
- Context manager support for clean resource management

Basic usage:
```python
from fast_fig import FFig
fig = FFig()  # Create figure with default medium template
fig.plot([1, 2, 3])  # Simple plotting
fig.show()  # Display figure
```

Advanced usage:
```python
with FFig("l", nrows=2, sharex=True) as fig:  # Large template, 2 rows sharing x-axis
    fig.plot([1, 2, 3], label="First")  # Plot in first axis/subplot
    fig.set_title("First plot")
    fig.next_axis()  # Switch to second axis/subplot
    fig.plot([0, 1, 2], [0, 1, 4], label="Second")  # Plot with x,y data
    fig.legend()  # Add legend
    fig.grid()  # Add grid
    fig.set_xlabel("X values")  # Label x-axis
    fig.save("plot.png", "pdf")  # Save as PNG and PDF
```

The following handlers provide direct access to matplotlib functionality:
- fig.current_axis: Current axes instance
- fig.handle_plot: Current plot instance
- fig.handle_axis: All axes instances
- fig.handle_fig: Figure instance

@author: fstutzki
"""

from __future__ import annotations

# %%
__author__ = "Fabian Stutzki"
__email__ = "fast@fast-apps.de"


import logging
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Self, Unpack

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt

from ._colors import AXES_PLOT_METHODS, ColorManager
from ._display import show_figure
from ._export import export_figure
from ._grid import SubplotGrid
from ._legends import LegendHandle, relabel
from ._limits import set_limits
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
    from matplotlib.collections import PathCollection, PolyCollection, QuadMesh
    from matplotlib.colorbar import Colorbar
    from matplotlib.colors import Colormap, Normalize
    from matplotlib.container import BarContainer
    from matplotlib.contour import QuadContourSet
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D

    from ._colors import PlotResult, _PlotMethod
    from ._grid import AxisGrid
    from ._options import FigureOptions, GridOptions, WatermarkOptions
    from ._plot_input import LineInput, LineOption, NormalizedPlot


type _SurfaceOption = DataLike | Colormap | Normalize | None


# %%
class FFig:
    """FFig simplifies handling of matplotlib figures.

    Use as
    from fast_fig import FFig
    fig = FFig('m')
    fig.plot([0,1,2,3,4],[0,1,1,2,3])
    fig.save('test.png')

    Can also be used as a context manager:
    with FFig() as fig:
        fig.plot(data)
        fig.save('plot.png')
    # Figure automatically closed

    @author: fstutzki
    """

    handle_fig: Figure

    def __enter__(self) -> Self:
        """Enter the context manager.

        Returns
        -------
        FFig
            The figure instance

        """
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit the context manager and close the figure.

        Parameters
        ----------
        exc_type : type[BaseException] | None
            The type of the exception that was raised
        exc_val : BaseException | None
            The instance of the exception that was raised
        exc_tb : TracebackType | None
            The traceback of the exception that was raised

        """
        self.close()

    def __repr__(self: FFig) -> str:
        """Return a string representation of the FFig instance."""
        return (
            f"FFig(template='{self.template}', nrows={self._grid.nrows}, "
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
        """Initialize a new FFig instance.

        Parameters
        ----------
        template : str, optional
            Template name defining figure style, by default "m".
            Available templates: "m" (medium), "s" (small), "l" (large),
            "ol" (one-line), "oe" (one-equation), "square"
        nrows : int, optional
            Number of subplot rows, by default 1
        ncols : int, optional
            Number of subplot columns, by default 1
        title : str | None, optional
            Figure title, placed on the axis of single-axis figures and as a
            figure-level suptitle otherwise, by default None. A later
            set_title() or suptitle() call replaces it.
        **kwargs : float | str | bool | dict | None
            Additional keyword arguments:
            - isubplot : int
                Initial subplot index, by default 0
            - sharex : bool
                Share x-axis between subplots, by default False
            - sharey : bool
                Share y-axis between subplots, by default False
            - show : bool
                Display the figure when saving, by default True.
            - block : bool
                Wait in save() and show() until all windows are closed, by
                default False. Has no effect together with show=False.
            - wspace : float | None
                Vertical space between subplots, by default None
            - hspace : float | None
                Horizontal space between subplots, by default None
            - presets : FigPresets | None
                Immutable source configuration, by default the built-in presets.
                Load files explicitly with FigPresets.from_json or .from_yaml.
                Explicit style and size arguments override this configuration.
            - colormap : str | None
                Default colormap for color-mapped plots (from preset)
            - width : float
                Figure width in cm (from template or preset)
            - height : float
                Figure height in cm (from template or preset)
            - fontfamily : str | Sequence[str]
                Font family name or names (from template or preset)
            - fontsize : float
                Font size in points (from template or preset)
            - linewidth : float
                Line width in points (from template or preset)

        Example
        -------
        >>> fig = FFig()  # Default medium template
        >>> fig = FFig("l", nrows=2, sharex=True)  # Large template, 2 rows sharing x-axis
        >>> fig = FFig("s", presets=FigPresets.from_json("my_presets.json"))

        """
        validate_figure_options(kwargs, (nrows, ncols), title)
        if not isinstance(template, str):
            msg = f"template must be a string, got {template!r}"
            raise TypeError(msg)
        self.template = template.lower()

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
        if self.template not in templates:
            available = ", ".join(sorted(templates))
            msg = f"Unknown template {template!r}; available templates: {available}"
            raise ValueError(msg)
        settings = resolve_template(templates[self.template], template_overrides(kwargs))

        colormap = kwargs.get("colormap")

        self.logger = logging.getLogger(self.__class__.__name__)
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
        self.handle_bar: BarContainer | None = None
        self.handle_plot: list[Line2D] | None = None
        self.handle_surface: QuadMesh | QuadContourSet | PathCollection | None = None
        self.linewidth = settings.linewidth

        with ExitStack() as rollback:
            with mpl.rc_context(self._style):
                self.handle_fig = plt.figure(
                    figsize=(settings.width / 2.54, settings.height / 2.54)
                )
                rollback.callback(plt.close, self.handle_fig)
            self._grid = SubplotGrid(self.handle_fig)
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
        # copy and pickle probe instances whose handles do not exist yet.
        if not {"_grid", "handle_fig"} <= vars(self).keys():
            msg = f"{type(self).__name__!r} object has no attribute {item!r}"
            raise AttributeError(msg)

        # Check attributes of current_axis
        if hasattr(self.current_axis, item):
            attribute = getattr(self.current_axis, item)
            if callable(attribute):
                tracks_plot = item in AXES_PLOT_METHODS
                if tracks_plot:
                    attribute = self._color_manager.track_plot(self.current_axis, attribute)
                if tracks_plot or item in AXES_STYLE_METHODS:
                    attribute = scoped(attribute, self._style)
            return attribute

        # Check attributes of handle_fig
        if hasattr(self.handle_fig, item):
            attribute = getattr(self.handle_fig, item)
            if callable(attribute) and item in FIGURE_STYLE_METHODS:
                return scoped(attribute, self._style)
            return attribute

        msg = f"'{item}' cannot be processed as axis or figure property.'"
        raise AttributeError(msg)

    @property
    def current_axis(self) -> Axes:
        """Return the axes used by subsequent plotting and styling calls."""
        return self._grid.current

    @current_axis.setter
    def current_axis(self, axis: Axes) -> None:
        """Draw on other axes of this figure, such as those returned by twinx()."""
        self._grid.current = axis

    @property
    def handle_axis(self) -> AxisGrid:
        """Return the managed subplots in Matplotlib's native grid shape."""
        return self._grid.layout

    @property
    def subplot_nrows(self) -> int:
        """Return the number of subplot rows."""
        return self._grid.nrows

    @property
    def subplot_ncols(self) -> int:
        """Return the number of subplot columns."""
        return self._grid.ncols

    @property
    def subplot_index(self) -> int:
        """Return the zero-based, row-wise index of the selected subplot."""
        return self._grid.index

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
        if self.current_axis not in self.handle_fig.axes:
            msg = "No plot exists yet to get color on this subplot"
            raise ValueError(msg)
        return self._color_manager.last_color(self.current_axis)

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
        """Set or create subplot configuration and select current axis.

        This method can be used in three ways:
        1. Select an existing subplot by index subplot(2), but you may also use next_axis()
        2. Create a new subplot grid with subplot(1,3)
        3. Create a new subplot grid with specific index with subplot(1,3,2)

        Parameters
        ----------
        *args : int
            Positional arguments can be:
            - Single int: subplot index to select
            - Two ints: (nrows, ncols) for new grid
            - Three ints: (nrows, ncols, index) for new grid with selection
        nrows : int | None, optional
            Number of rows in subplot grid, by default None
        ncols : int | None, optional
            Number of columns in subplot grid, by default None
        index : int | None, optional
            Index of subplot to select (0-based), by default None
        wspace : float | None, optional
            Horizontal space between subplots, by default None
        hspace : float | None, optional
            Vertical space between subplots, by default None
        sharex : bool | str, optional
            Share x-axis between subplots, by default False
            Can be bool or {'none', 'all', 'row', 'col'}
        sharey : bool | str, optional
            Share y-axis between subplots, by default False
            Can be bool or {'none', 'all', 'row', 'col'}

        Examples
        --------
        >>> fig.subplot(0)  # Select first subplot
        >>> fig.subplot()  # Select next subplot
        >>> fig.subplot(2, 2)  # Create 2x2 grid
        >>> fig.subplot(2, 2, 1)  # Create 2x2 grid and select index 1
        >>> fig.subplot(nrows=2, ncols=2, sharex=True)  # 2x2 grid sharing x-axis

        Notes
        -----
        - Subplot indices are 0-based and ordered row-wise
        - A new grid clears the existing figure only after the new axes are prepared.
          Invalid requests and failures preparing the axes leave the current grid intact.
        - When sharing axes, 'all' shares between all subplots,
          'row' shares within rows, 'col' shares within columns

        """
        if len(args) == 1:
            index = args[0]
        elif len(args) == 2:  # noqa: PLR2004
            nrows, ncols = args
        elif len(args) == 3:  # noqa: PLR2004
            nrows, ncols, index = args
        elif len(args) > 3:  # noqa: PLR2004
            msg = "Invalid arguments for subplot"
            raise ValueError(msg)

        if nrows is None and ncols is None:
            self.set_current_axis(index=index)
            return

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
                clear_figure=self.handle_fig.clf,
            )

    @contextmanager
    def _replacing_grid(self) -> Generator[None]:
        """Style a grid replacement, then reset the state derived from the old axes."""
        with mpl.rc_context(self._style):
            yield
            self._reset_plot_handles()
            self._color_manager.reset()
            self._color_manager.apply(self._grid.axes)
            if self._title is not None:
                self._apply_title(self._title)

    @with_style
    def bar_plot(self: FFig, *args: DataLike, **kwargs: DataLike) -> BarContainer:
        """Create a bar plot.

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's bar. Common usage:
            - x : array-like
                The x coordinates of the bars
            - height : array-like
                The height of the bars
            - width : float or array-like, optional
                The width(s) of the bars, default 0.8
        **kwargs : DataLike
            Additional keyword arguments passed to bar. Common ones:
            - color : color or list of colors
                The colors of the bars
            - alpha : float
                Transparency, between 0 (transparent) and 1 (opaque)
            - align : {'center', 'edge'}, default 'center'
                Alignment of the bars to the x coordinates
            - label : str
                Label for the legend
            - bottom : array-like, optional
                The y coordinates of the bottom edges of the bars

        Returns
        -------
        matplotlib.container.BarContainer
            Container with all the bars and optionally errorbars

        Examples
        --------
        >>> fig.bar_plot([1, 2, 3], [4, 5, 6])  # Simple bar plot
        >>> fig.bar_plot([1, 2, 3], [4, 5, 6], width=0.5, color='red')  # Customized bars
        >>> fig.bar_plot([1, 2], [4, 5], yerr=[0.5, 0.5])  # With error bars
        >>> fig.bar_plot([1, 2], [4, 5], bottom=[1, 1])  # Stacked bars

        """
        self.handle_bar = self._track_native_plot(self.current_axis.bar)(*args, **kwargs)
        return self.handle_bar

    def _track_native_plot[T: PlotResult](self, method: _PlotMethod[..., T]) -> Callable[..., T]:
        """Retain artist types at the boundary for open Matplotlib arguments."""
        return self._color_manager.track_plot(self.current_axis, method)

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
        return self._plot_lines(self.current_axis.plot, normalize_plot_input(args, kwargs))

    @with_style
    def semilogx(
        self: FFig,
        *args: LineInput,
        **kwargs: LineOption,
    ) -> list[Line2D]:
        """Create a plot with logarithmic x-axis scaling.

        Parameters
        ----------
        *args
            Accepts the same input conveniences as ``plot()``.
        **kwargs
            Native Matplotlib options, including ``base``, ``subs``,
            ``nonpositive``, and named-data lookup via ``data=``.

        Returns
        -------
        list[Line2D]
            List of line objects representing the plotted data

        Example
        -------
        >>> fig.semilogx([1, 10, 100], [1, 2, 3])

        """
        return self._plot_lines(self.current_axis.semilogx, normalize_plot_input(args, kwargs))

    @with_style
    def semilogy(
        self: FFig,
        *args: LineInput,
        **kwargs: LineOption,
    ) -> list[Line2D]:
        """Create a plot with logarithmic y-axis scaling.

        Parameters
        ----------
        *args
            Accepts the same input conveniences as ``plot()``.
        **kwargs
            Native Matplotlib options, including ``base``, ``subs``,
            ``nonpositive``, and named-data lookup via ``data=``.

        Returns
        -------
        list[Line2D]
            List of line objects representing the plotted data

        Example
        -------
        >>> fig.semilogy([1, 2, 3], [1, 10, 100])

        """
        return self._plot_lines(self.current_axis.semilogy, normalize_plot_input(args, kwargs))

    @with_style
    def loglog(self, *args: LineInput, **kwargs: LineOption) -> list[Line2D]:
        """Create a line plot with two logarithmic axes; accepts the same input as plot()."""
        return self._plot_lines(self.current_axis.loglog, normalize_plot_input(args, kwargs))

    @with_style
    def step(self, *args: LineInput, **kwargs: LineOption) -> list[Line2D]:
        """Create a step plot.

        A single dataset (and an optional format string) follows the input
        rules of plot(). Explicit x and y values follow Matplotlib.

        Example:
        -------
        >>> fig.step([1, 3, 2], where="mid")

        """
        return self._plot_lines(self.current_axis.step, normalize_step_input(args, kwargs))

    def _plot_lines(
        self,
        method: _PlotMethod[..., list[Line2D]],
        normalized: NormalizedPlot,
    ) -> list[Line2D]:
        calls, xlabel = normalized
        tracked = self._color_manager.track_plot(self.current_axis, method)
        lines: list[Line2D] = []
        for native_args, native_options in calls:
            lines.extend(tracked(*native_args, **native_options))
        if xlabel is not None:
            self.set_xlabel(xlabel)
        self.handle_plot = lines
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
        """Fill the area between two curves.

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's fill_between. Common usage:
            - x : array-like
                The x coordinates
            - y1, y2 : array-like
                The y coordinates between which to fill
        color : DataLike | None, optional
            Color for filling, by default None: the last plot color, or the
            next cycle color on an empty subplot
        alpha : float, optional
            Transparency, by default 0.1
        linewidth : float, optional
            Width of the boundary line, by default 0
        **kwargs : DataLike
            Additional keyword arguments passed to fill_between

        Returns
        -------
        mpl.collections.PolyCollection
            The filled area

        Example
        -------
        >>> x = np.linspace(0, 2, 100)
        >>> y1 = np.sin(2*np.pi*x)
        >>> y2 = np.sin(2*np.pi*x) + 0.2
        >>> fig.fill_between(x, y1, y2, alpha=0.3)

        """
        if color is None:
            try:
                color = self.last_color
            except ValueError:
                color = self.get_next_color()
        return self._track_native_plot(self.current_axis.fill_between)(
            *args,
            color=color,
            alpha=alpha,
            linewidth=linewidth,
            **kwargs,
        )

    def get_next_color(self) -> npt.ArrayLike:
        """Return next color code used for plot.

        This advances only the current axis's native line cycle. It does not
        consume the separate fill/scatter cycle or change last_color.

        Returns
        -------
        numpy.typing.ArrayLike
            Next color specification from Matplotlib's line cycle

        """
        return self._color_manager.get_next_color(self.current_axis)

    @with_style
    def pcolor(
        self: FFig,
        *args: DataLike,
        **kwargs: _SurfaceOption,
    ) -> QuadMesh:
        """Create a pseudocolor plot of a 2D array.

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's pcolormesh. Common usage:
            - C : array-like
                2D array of color values
            - X, Y : array-like, optional
                Coordinates of the quadrilateral corners
        **kwargs : DataLike
            Keyword arguments passed to matplotlib's pcolormesh. Common ones:
            - cmap : str or Colormap, optional
                Colormap to use instead of the figure's default
            - vmin, vmax : float, optional
                Minimum and maximum values for colormap scaling
            - shading : {'flat', 'nearest', 'gouraud'}, optional
                How to shade the colormap

        Returns
        -------
        mpl.collections.QuadMesh
            The pseudocolor plot

        Example
        -------
        >>> x, y = np.meshgrid(np.linspace(-2, 2, 100), np.linspace(-2, 2, 100))
        >>> z = np.exp(-(x**2 + y**2))
        >>> fig.pcolor(z)
        >>> fig.colorbar()  # Add a colorbar

        """
        self.handle_surface = self._track_native_plot(self.current_axis.pcolormesh)(*args, **kwargs)
        return self.handle_surface

    @with_style
    def pcolor_log(
        self: FFig,
        *args: DataLike,
        vmin: float | None = None,
        vmax: float | None = None,
        **kwargs: _SurfaceOption,
    ) -> QuadMesh:
        """Create a pseudocolor plot with logarithmic color scaling.

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's pcolormesh. Common usage:
            - C : array-like
                2D array of color values (must be positive for log scale)
            - X, Y : array-like, optional
                Coordinates of the quadrilateral corners
        vmin : float | None, optional
            Minimum value for logarithmic scaling, by default None.
            If None, uses the minimum of the data
        vmax : float | None, optional
            Maximum value for logarithmic scaling, by default None.
            If None, uses the maximum of the data
        **kwargs : DataLike
            Additional keyword arguments passed to matplotlib's pcolormesh.
            Same as pcolor() with the addition of logarithmic normalization

        Returns
        -------
        mpl.collections.QuadMesh
            The pseudocolor plot with logarithmic color scaling

        Example
        -------
        >>> x, y = np.meshgrid(np.linspace(-2, 2, 100), np.linspace(-2, 2, 100))
        >>> z = np.exp(-(x**2 + y**2)) + 1  # Add 1 to ensure positive values
        >>> fig.pcolor_log(z, vmin=0.1, vmax=2)
        >>> fig.colorbar()

        """
        kwargs.pop("norm", None)
        norm = mpl.colors.LogNorm(vmin=vmin, vmax=vmax)
        self.handle_surface = self._track_native_plot(self.current_axis.pcolormesh)(
            *args, norm=norm, **kwargs
        )
        return self.handle_surface

    @with_style
    def pcolor_square(
        self: FFig,
        *args: DataLike,
        **kwargs: _SurfaceOption,
    ) -> QuadMesh:
        """Create a square pseudocolor plot with hidden axes.

        Similar to pcolor() but creates a plot with:
        - Equal aspect ratio (square)
        - Hidden axes and ticks

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's pcolormesh. Common usage:
            - C : array-like
                2D array of color values
            - X, Y : array-like, optional
                Coordinates of the quadrilateral corners
        **kwargs : DataLike
            Additional keyword arguments passed to matplotlib's pcolormesh.
            Same as pcolor() but with hidden axes

        Returns
        -------
        mpl.collections.QuadMesh
            The square pseudocolor plot

        Example
        -------
        >>> data = np.random.rand(10, 10)  # Create 10x10 random matrix
        >>> fig.pcolor_square(data)  # Plot as square with hidden axes
        >>> fig.colorbar()  # Optionally add a colorbar

        """
        self.handle_surface = self._track_native_plot(self.current_axis.pcolormesh)(*args, **kwargs)
        self.current_axis.axis("off")
        self.current_axis.set_aspect("equal")
        self.current_axis.xaxis.set_ticks([])
        self.current_axis.yaxis.set_ticks([])
        return self.handle_surface

    @with_style
    def contour(
        self: FFig,
        *args: DataLike,
        **kwargs: _SurfaceOption,
    ) -> QuadContourSet:
        """Create a 2D contour plot.

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's contour. Common usage:
            - Z : array-like
                The height values over which the contour is drawn
            - levels : int or array-like, optional
                Number of contour levels or list of levels
        **kwargs : DataLike
            Keyword arguments passed to matplotlib's contour. Common ones:
            - colors : color string or sequence of colors
            - alpha : float
            - linestyles : string or tuple

        Returns
        -------
        mpl.contour.QuadContourSet
            The contour plot object

        Example
        -------
        >>> x, y = np.meshgrid(np.linspace(-2, 2, 100), np.linspace(-2, 2, 100))
        >>> z = np.exp(-(x**2 + y**2))
        >>> fig.contour(z, levels=[0.2, 0.5, 0.8], colors='black')

        """
        self.handle_surface = self._track_native_plot(self.current_axis.contour)(*args, **kwargs)
        return self.handle_surface

    @with_style
    def scatter(
        self: FFig,
        *args: DataLike,
        **kwargs: _SurfaceOption,
    ) -> PathCollection:
        """Create a scatter plot.

        Parameters
        ----------
        *args : DataLike
            Arguments passed to matplotlib's scatter. Common usage:
            - x, y : array-like
                The data positions
            - s : float | array-like, optional
                The marker size in points**2
            - c : color or array-like, optional
                The marker colors
        **kwargs : DataLike
            Keyword arguments passed to matplotlib's scatter. Common ones:
            - alpha : float
                The alpha blending value, between 0 (transparent) and 1 (opaque)
            - marker : str
                The marker style
            - cmap : str or Colormap
                A colormap for coloring the markers
            - label : str
                Label for the legend

        Returns
        -------
        mpl.collections.PathCollection
            The scatter plot collection

        Example
        -------
        >>> x = np.random.rand(50)
        >>> y = np.random.rand(50)
        >>> colors = np.random.rand(50)
        >>> fig.scatter(x, y, c=colors, s=500*colors, alpha=0.5, cmap='viridis')

        """
        self.handle_surface = self._track_native_plot(self.current_axis.scatter)(*args, **kwargs)
        return self.handle_surface

    @with_style
    def colorbar(
        self: FFig,
        cax: Axes | None = None,
        *,
        mappable: ScalarMappable | None = None,
        use_gridspec: bool = True,
        **kwargs: float | str | bool,
    ) -> Colorbar:
        """Add a colorbar to the current plot.

        Parameters
        ----------
        cax : Axes | None, optional
            Axes for the colorbar, otherwise created beside the current subplot.
        mappable : ScalarMappable | None, optional
            Attached colorbar source on the current subplot. Defaults to the last
            still-attached mappable returned by an FFig plotting method on that subplot.
        use_gridspec : bool, optional
            Place an automatically created colorbar using the subplot's gridspec.
        **kwargs : float | str | bool
            Keyword arguments passed to colorbar. Common ones:
            - label : str
                Label for the colorbar
            - orientation : {'vertical', 'horizontal'}
                Colorbar orientation

        Returns
        -------
        mpl.colorbar.Colorbar
            The colorbar object

        Raises
        ------
        ValueError
            If there is no live mappable on the current subplot, or the explicit one
            is not attached to it.

        Example
        -------
        >>> fig.pcolor(data)
        >>> fig.colorbar(label='Values')

        """
        axis = self.current_axis
        source = (
            self._color_manager.resolve_mappable(axis, mappable)
            if axis in self.handle_fig.axes
            else None
        )
        if source is None:
            msg = "No live mappable is available on the current subplot for a colorbar"
            raise ValueError(msg)
        colorbar = self.handle_fig.colorbar(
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
        """Add a grid to the current plot.

        Parameters
        ----------
        visible, which, axis
            Native grid visibility, tick selection, and axis selection.
        color : str, optional
            Grid line color, by default "grey"
        alpha : float, optional
            Grid line transparency, by default 0.2
        **kwargs : int | str | bool
            Additional line properties, such as ``linestyle``.

        Example
        -------
        >>> fig.plot(data)
        >>> fig.grid(alpha=0.3, linestyle='--')

        """
        self.current_axis.grid(visible, which, axis, color=color, alpha=alpha, **kwargs)

    def set_xlim(self: FFig, xmin: npt.ArrayLike = np.inf, xmax: float = -np.inf) -> None:
        """Set finite x bounds or tightly fit current data when called without bounds.

        A two-element sequence supplies both bounds. Nonfinite explicit bounds
        leave that edge unchanged; equal bounds leave the view unchanged.
        Automatic fitting refreshes live artists, includes shared axes, preserves
        inversion, and enables x autoscaling with zero margin. Configure padding
        afterward with ``margins(x=...)``. Invalid bounds raise TypeError or ValueError.
        """
        set_limits(self.current_axis, "x", (xmin, xmax))

    def set_ylim(self: FFig, ymin: npt.ArrayLike = np.inf, ymax: float = -np.inf) -> None:
        """Set finite y bounds or tightly fit current data when called without bounds.

        Accepts the same bound forms as set_xlim(). Automatic fitting enables
        y autoscaling with zero margin; ``margins(y=...)`` adds padding afterward.
        Empty data preserve the view; constant data use Matplotlib's nonsingular
        expansion. Invalid bounds raise TypeError or ValueError.
        """
        set_limits(self.current_axis, "y", (ymin, ymax))

    @with_style
    def legend(
        self: FFig,
        *args: Sequence[LegendHandle] | Sequence[str],
        labels: str | Sequence[str] | None = None,
        **kwargs: float | str | bool | Sequence[LegendHandle] | Sequence[str],
    ) -> None:
        """Insert legend based on labels given in plot(x,y,label='Test1') etc.

        Parameters
        ----------
        *args : sequence
            Native explicit handles/labels or positional labels.
        labels : str | Sequence[str] | None, optional
            Rename supported datasets in native legend order, including unlabeled
            datasets. A string is one label; the count must match exactly.
            With explicit handles, labels use Matplotlib's native semantics.
        **kwargs
            Keyword arguments passed to matplotlib's legend

        """
        if args or "handles" in kwargs:
            if labels is not None:
                kwargs["labels"] = [labels] if isinstance(labels, str) else labels
            self.current_axis.legend(*args, **kwargs)
            return
        if labels is not None:
            relabel(self.current_axis, labels)
        if self.legend_count():
            self.current_axis.legend(**kwargs)
        elif (legend := self.current_axis.get_legend()) is not None:
            legend.remove()

    def legend_entries(self) -> tuple[list[LegendHandle], list[str]]:
        """Return handle and labels of legend.

        Returns
        -------
        tuple[list[Artist | Container], list[str]]
            Tuple containing:
            - Native artist/container handles, one per legend entry
            - List of strings representing labels

        """
        handles, labels = self.current_axis.get_legend_handles_labels()
        # The native list includes containers despite Matplotlib's Artist-only stub.
        return list(handles), labels

    def legend_count(self) -> int:
        """Return number of legend entries.

        Returns
        -------
        int
            Number of entries in the legend

        """
        handles, _ = self.legend_entries()
        return len(handles)

    def get_all_labels(self) -> list[str]:
        """Get legend-eligible dataset labels in subplot order.

        Returns
        -------
        list[str]
            List of all labels

        """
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
            self.handle_fig.suptitle(title)
        else:
            self._grid.axes[0].set_title(title)

    @with_style
    def set_parameters(self: FFig) -> None:
        """Set figure parameters for optimal layout.

        This function is called automatically by save() and show().
        It performs the following:
        - Applies tight_layout() to optimize spacing
        - Adjusts subplot spacing if specified during creation

        Notes
        -----
        TypeError and ValueError from tight_layout are logged and ignored.
        Subplot spacing is only adjusted if:
        - hspace was specified and there are multiple rows
        - wspace was specified and there are multiple columns

        """
        try:
            self.handle_fig.tight_layout()
        except (ValueError, TypeError):
            self.logger.exception("set_parameters(): Tight layout cannot be set!")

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
        """Include watermark image to plot.

        Parameters
        ----------
        img : str | Path
            Path to image file
        xpos : int
            X offset of watermark in pixels
        ypos : int
            Y offset of watermark in pixels
        alpha : float
            Transparency of watermark
        zorder : float
            Z-order of watermark
        **kwargs : float | str | bool
            Additional keyword arguments passed to figimage

        Raises
        ------
        FileNotFoundError
            If image file does not exist

        """
        img_path = Path(img)
        if img_path.is_file():
            img_array = plt.imread(img_path)
            self.handle_fig.figimage(img_array, xpos, ypos, alpha=alpha, zorder=zorder, **kwargs)
        else:
            msg = f"Watermark image not found: {img_path}"
            raise FileNotFoundError(msg)

    def show(self: FFig, *, block: bool | None = None) -> None:
        """Apply the layout and display this figure.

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
        show_figure(self.handle_fig, block=block)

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
        """Save figure as image (png, pdf...).

        Parameters
        ----------
        filename : str | Path | None
            Base filename to save to. Without a supported extension, the whole
            name is kept and .png is appended ("run_0.5" gives "run_0.5.png").
            None refreshes this figure without writing files.
        *args : int | str
            Can include:
            - Integer for DPI value
            - Strings for additional formats (e.g., 'pdf', '.pdf')
        transparent : bool | None, optional
            Whether to save with transparent background, using Matplotlib's
            configured default when None.
        show : bool | None, optional
            Whether to display after exporting and drawing, including when
            filename is None. None inherits the figure's default (True unless
            set to False at construction). This override applies only to this call.
        block : bool | None, optional
            Whether displaying waits until all open windows are closed. None
            inherits the figure's default (False unless set at construction).
        **kwargs : float | str | bool
            Additional arguments passed to savefig. Common ones:
            - dpi : int, default=300
                The resolution in dots per inch
            - bbox_inches : str
                How to trim the figure
            - transparent : bool
                Whether to save with transparent background

        Notes
        -----
        The owned figure is drawn without changing pyplot's active figure.

        Exports stop at the first failure and propagate the original exception.
        Files written before a failure remain; no partial path list is returned.

        Returns
        -------
        list[Path]
            Paths in filename-format-first order, followed by additional formats
            in request order. Duplicate formats are written once.

        Examples
        --------
        >>> fig.save('plot.png', 600)  # Save as PNG with 600 dpi
        >>> fig.save('plot.png', 'pdf')  # Save as both PNG and PDF
        >>> fig.save('plot', '.png', '.pdf', '.svg')  # Save in multiple formats
        >>> fig.save('plot.png', show=False)  # Export without displaying
        >>> paths = fig.save('plot.png')  # Get saved paths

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
                self.handle_fig, filename, args, transparent=transparent, savefig_options=kwargs
            )

        self.handle_fig.canvas.draw()
        if display:
            show_figure(self.handle_fig, block=block)

        return saved_files

    def _reset_plot_handles(self, axis: Axes | None = None) -> None:
        """Discard handles cleared from one axis, or all handles when rebuilding the grid."""
        if axis is None or (
            self.handle_plot is not None
            and all(line.axes is None or line.axes is axis for line in self.handle_plot)
        ):
            self.handle_plot = None
        if axis is None or (
            self.handle_bar is not None
            and all(patch.axes is None or patch.axes is axis for patch in self.handle_bar.patches)
        ):
            self.handle_bar = None
        if axis is None or (
            self.handle_surface is not None
            and (self.handle_surface.axes is None or self.handle_surface.axes is axis)
        ):
            self.handle_surface = None

    @with_style
    def cla(self) -> None:
        """Clear only the current subplot, discard its handles, and restart its cycle."""
        axis = self.current_axis
        self._grid.remove_colorbars(axis)
        axis.cla()
        self._reset_plot_handles(axis)
        self._color_manager.reset_axis(axis)
        if self._title is not None and self._grid.axes == (axis,):
            self._apply_title(self._title)

    def clf(self, *args: bool, **kwargs: bool) -> None:
        """Rebuild the figure; forward native ``keep_observers=False`` arguments."""
        self.clear(*args, **kwargs)

    def clear(self: FFig, *args: bool, **kwargs: bool) -> None:
        """Clear figure content to reuse the figure.

        Clears all plots, colorbars, and stored artist handles, then recreates
        the configured subplot grid with its selection, sharing, spacing,
        styles, and cycles intact. Failures propagate to the caller.

        Parameters
        ----------
        *args : bool
            Positional keep_observers flag passed to matplotlib's clf().
        **kwargs : bool
            Keyword keep_observers flag passed to matplotlib's clf().

        Example
        -------
        >>> fig.plot(data1)
        >>> fig.clear()  # Clear for reuse
        >>> fig.plot(data2)  # Plot new data

        """
        with self._replacing_grid():
            self._grid.rebuild(
                cycle=self._color_manager.configured_cycle,
                clear_figure=lambda: self.handle_fig.clf(*args, **kwargs),
            )

    def close(self: FFig) -> None:
        """Close the figure window and deregister it from pyplot.

        Closing an already deregistered figure has no effect. The Python
        figure remains usable for plotting, clearing, and exporting without
        reopening its window. Context manager exit calls this method.
        Failures propagate to the caller.

        Example:
        -------
        >>> fig.plot(data)
        >>> fig.save('plot.png')
        >>> fig.close()  # Clean up when done

        """
        plt.close(self.handle_fig)


# %%
if __name__ == "__main__":
    fig = FFig()
    fig.plot()
    fig.show()
