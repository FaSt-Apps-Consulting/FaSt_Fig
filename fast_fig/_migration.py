# Copyright (c) 2026 Fabian Stutzki
"""Name the replacements of attributes removed from FFig."""

from __future__ import annotations

from typing import Final

_AXES: Final = "axes (a flat tuple in row-wise order)"
_RETURNED: Final = "the artist returned by the plotting method"
_REPLACEMENTS: Final = {
    "bar_plot": "bar()",
    "current_axis": "ax",
    "figure_show": "the show argument of FFig() or save()",
    "handle_axis": _AXES,
    "handle_bar": _RETURNED,
    "handle_fig": "figure",
    "handle_plot": "lines",
    "handle_surface": _RETURNED,
    "linewidth": "the linewidth argument of FFig()",
    "logger": "logging.getLogger('fast_fig')",
    "subplot_hspace": "the hspace argument of FFig() or subplot()",
    "subplot_index": "index",
    "subplot_ncols": "ncols",
    "subplot_nrows": "nrows",
    "subplot_sharex": "the sharex argument of FFig() or subplot()",
    "subplot_sharey": "the sharey argument of FFig() or subplot()",
    "subplot_wspace": "the wspace argument of FFig() or subplot()",
}


def removal_message(name: str) -> str | None:
    """Return migration guidance for a removed attribute."""
    replacement = _REPLACEMENTS.get(name)
    return None if replacement is None else f"FFig.{name} was removed; use {replacement} instead"
