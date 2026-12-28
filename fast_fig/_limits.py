# Copyright (c) 2023 Fabian Stutzki
"""Axis limit parsing and tight fitting through Matplotlib autoscaling."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, assert_never

import numpy as np

if TYPE_CHECKING:
    from collections.abc import Sequence

    import numpy.typing as npt
    from matplotlib.axes import Axes


def set_limits(
    axis: Axes, dimension: Literal["x", "y"], bounds: tuple[npt.ArrayLike, float]
) -> None:
    """Apply finite explicit bounds, or refit live artists with zero margin."""
    match dimension:
        case "x":
            setter = axis.set_xlim
            getter = axis.get_xlim
            shared_axes = axis.get_shared_x_axes()
        case "y":
            setter = axis.set_ylim
            getter = axis.get_ylim
            shared_axes = axis.get_shared_y_axes()
        case unreachable:
            assert_never(unreachable)

    try:
        lower = np.asarray(bounds[0], dtype=float)
    except OverflowError as error:
        msg = "Limits must be representable as floats"
        raise ValueError(msg) from error
    if lower.ndim == 0:
        low, high = float(lower), bounds[1]
        if np.ndim(high) != 0:
            msg = "The upper limit must be a scalar when supplied separately"
            raise ValueError(msg)
    else:
        if lower.shape != (2,):
            msg = "Limits must be a scalar or a pair of bounds"
            raise ValueError(msg)
        low, high = map(float, lower)

    if low == np.inf and high == -np.inf:
        _fit(dimension, shared_axes.get_siblings(axis))
        return

    finite_low, finite_high = np.isfinite(low), np.isfinite(high)
    current_low, current_high = getter()
    if (low if finite_low else current_low) == (high if finite_high else current_high):
        return
    if finite_low or finite_high:
        setter(low if finite_low else None, high if finite_high else None)


def _fit(dimension: Literal["x", "y"], siblings: Sequence[Axes]) -> None:
    """Fit shared axes using one common zero-margin policy."""
    for sibling in siblings:
        _refresh_limits(sibling)
    if any(
        np.isfinite(getattr(sibling.dataLim, f"interval{dimension}")).any() for sibling in siblings
    ):
        for sibling in siblings:
            sibling.autoscale(axis=dimension, tight=True)


def _refresh_limits(axis: Axes) -> None:
    """Refresh all live collections, including meshes omitted by native relim."""
    axis.relim()
    for collection in axis.collections:
        data_limits = collection.get_datalim(axis.transData)
        points = data_limits.get_points()
        if np.isfinite(data_limits.minpos).any():
            minimum = np.where(np.isfinite(data_limits.minpos), data_limits.minpos, points[0])
            points = np.concatenate([points, [minimum]])
        transform = collection.get_transform()
        offsets = collection.get_offset_transform()
        data_x, data_y = getattr(
            transform, "contains_branch_separately", transform.contains_branch_seperately
        )(axis.transData)
        offset_x, offset_y = getattr(
            offsets, "contains_branch_separately", offsets.contains_branch_seperately
        )(axis.transData)
        axis.update_datalim(points, updatex=data_x or offset_x, updatey=data_y or offset_y)
