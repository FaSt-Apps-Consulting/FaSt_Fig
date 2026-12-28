# Copyright (c) 2026 Fabian Stutzki
"""Create figures with or without a pyplot window, and display them."""

from __future__ import annotations

from typing import cast

import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


def create_figure(figsize: tuple[float, float], *, hidden: bool) -> Figure:
    """Create a figure, keeping a hidden one unknown to pyplot.

    Notebooks and ``plt.show()`` display every figure pyplot knows, so a hidden
    figure must not be registered there until it is displayed explicitly.
    """
    if not hidden:
        return plt.figure(figsize=figsize)
    figure = Figure(figsize=figsize)
    FigureCanvasAgg(figure)
    return figure


def register_figure(figure: Figure) -> None:
    """Hand a hidden figure to pyplot, which creates its window; repeated calls do nothing."""
    if figure.canvas.manager is None:
        # Matplotlib before 3.11 adopts an existing figure only through FigureClass.
        plt.figure(FigureClass=cast("type[Figure]", lambda **_: figure))


def show_figure(figure: Figure, *, block: bool) -> None:
    """Show the figure's own window, or run the native event loop until windows close.

    Backends without windows, such as Jupyter's inline backend, only offer a
    display of all open figures.
    """
    if block:
        plt.show(block=True)
        return
    manager = figure.canvas.manager
    if manager is None or not plt.fignum_exists(manager.num):
        return  # A closed figure has no window; do not display the others instead.
    if figure.canvas.required_interactive_framework is None:
        plt.show(block=False)
        return
    manager.show()
    # Paint now: a non-blocking script may not return to an event loop.
    figure.canvas.draw_idle()
    figure.canvas.flush_events()
