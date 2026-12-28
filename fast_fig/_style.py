# Copyright (c) 2026 Fabian Stutzki
"""Scope Matplotlib defaults to individual figure operations."""

from __future__ import annotations

from functools import wraps
from typing import TYPE_CHECKING, Final, Protocol

import matplotlib as mpl

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Concatenate


AXES_STYLE_METHODS: Final = frozenset(
    {
        "annotate",
        "bar_label",
        "clabel",
        "pie_label",
        "quiverkey",
        "text",
        "set_title",
        "set_xticks",
        "set_yticks",
        "set_xticklabels",
        "set_yticklabels",
        "twinx",
        "twiny",
        "secondary_xaxis",
        "secondary_yaxis",
        "inset_axes",
        "indicate_inset",
        "indicate_inset_zoom",
        "table",
    }
)
FIGURE_STYLE_METHODS: Final = frozenset(
    {
        "add_axes",
        "add_subplot",
        "subplots",
        "subplot_mosaic",
        "subfigures",
        "suptitle",
        "supxlabel",
        "supylabel",
    }
)


class _StyleOwner(Protocol):
    """Describe the validated defaults stored by an FFig."""

    _style: mpl.RcParams


def scoped[**P, T](method: Callable[P, T], parameters: mpl.RcParams) -> Callable[P, T]:
    """Scope a delegated native method without changing its call or result."""

    @wraps(method)
    def styled(*args: P.args, **kwargs: P.kwargs) -> T:
        with mpl.rc_context(parameters):
            return method(*args, **kwargs)

    return styled


def with_style[S: _StyleOwner, **P, T](
    method: Callable[Concatenate[S, P], T],
) -> Callable[Concatenate[S, P], T]:
    """Use an FFig's defaults during one of its own artist-creation operations."""

    @wraps(method)
    def styled(self: S, *args: P.args, **kwargs: P.kwargs) -> T:
        with mpl.rc_context(self._style):
            return method(self, *args, **kwargs)

    return styled
