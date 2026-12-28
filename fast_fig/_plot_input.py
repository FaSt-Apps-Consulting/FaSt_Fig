# Copyright (c) 2026 Fabian Stutzki
"""Interpret FFig's line-plot conveniences before dispatch to Matplotlib."""

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import Final

import numpy as np
import numpy.typing as npt
import pandas as pd

type DataLike = npt.ArrayLike | pd.DataFrame | pd.Series | pd.Index
type LineInput = DataLike | date | Sequence[date]
type LineOption = LineInput | Mapping[str, LineInput] | None
type _PlotCall = tuple[tuple[LineInput, ...], Mapping[str, LineOption]]
type NormalizedPlot = tuple[Iterable[_PlotCall], str | None]

_MATRIX_NDIM: Final = 2
_DATA_WITH_FORMAT: Final = 2
_XY_WITH_FORMAT: Final = 3
_SAMPLE: Final = ((1, 1, 0), (2, 0, 2), (3, 3, 2), (4, 2, 3), (5, 4, 4), (6, 6, 5), (7, 6, 4))


def normalize_plot_input(
    args: tuple[LineInput, ...], options: Mapping[str, LineOption]
) -> NormalizedPlot:
    """Return native calls in dataset order and any DataFrame x-axis label."""
    if "data" in options:
        data = options["data"]
        if not args and data is not None and not isinstance(data, (Mapping, pd.DataFrame)):
            msg = "Pass plot values as a positional argument; data= is for named data lookup."
            raise TypeError(msg)
        return ((args, options),), None

    args = args or (_SAMPLE,)
    first, *rest = args
    if not rest or (len(rest) == 1 and isinstance(rest[0], str)):
        return _implicit_coordinates(first, rest, options)

    if len(rest) == 1 or (len(args) == _XY_WITH_FORMAT and isinstance(rest[1], str)):
        y, *fmt = rest
        if isinstance(y, (list, tuple)) and y:
            y_shape = np.asanyarray(y[0]).shape
            if (
                y_shape
                and y_shape == np.asanyarray(first).shape
                and all(np.asanyarray(values).shape == y_shape for values in y[1:])
            ):
                return (((first, values, *fmt), options) for values in y), None

    return ((args, options),), None


def normalize_step_input(
    args: tuple[LineInput, ...], options: Mapping[str, LineOption]
) -> NormalizedPlot:
    """Apply the single-dataset rules of plot(), adding the x values step() requires."""
    has_format = len(args) == _DATA_WITH_FORMAT and isinstance(args[1], str)
    if "data" in options or not (len(args) == 1 or has_format):
        return ((args, options),), None
    calls, xlabel = normalize_plot_input(args, options)
    return (
        (values if len(values) != len(args) else _with_positions(values), native_options)
        for values, native_options in calls
        if values
    ), xlabel


def _with_positions(values: tuple[LineInput, ...]) -> tuple[LineInput, ...]:
    y = np.atleast_1d(np.asanyarray(values[0]))
    return np.arange(y.size), y, *values[1:]


def _implicit_coordinates(
    data: LineInput, fmt: Sequence[LineInput], options: Mapping[str, LineOption]
) -> NormalizedPlot:
    if isinstance(data, pd.DataFrame):
        index = data.index
        xlabel = "Date" if isinstance(index, pd.DatetimeIndex) else index.name
        calls = (
            ((index, values, *fmt), {"label": str(column), **options})
            for column, values in data.items()
        )
        return calls if len(data.columns) else (((), options),), str(xlabel) if xlabel else None

    array = np.asanyarray(data)
    if array.ndim != _MATRIX_NDIM:
        return (((array, *fmt), options),), None
    if 1 in array.shape:
        return (((array.reshape(-1), *fmt), options),), None
    if array.shape[1] == 0:
        return (((), options),), None
    return (((array[:, 0], column, *fmt), options) for column in array.T[1:]), None
