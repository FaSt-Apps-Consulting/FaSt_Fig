# Copyright (c) 2026 Fabian Stutzki
"""Display one figure without blocking, or wait for all open windows."""

from __future__ import annotations

from typing import TYPE_CHECKING

import matplotlib.pyplot as plt

if TYPE_CHECKING:
    from matplotlib.figure import Figure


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
