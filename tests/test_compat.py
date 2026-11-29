# Copyright (c) 2023 Fabian Stutzki
"""Tests for compatibility across Matplotlib versions."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from matplotlib.transforms import Bbox

from fast_fig import FFig

if TYPE_CHECKING:
    import pytest

SHOW = False


def test_collection_limits_without_native_relim_support(monkeypatch: pytest.MonkeyPatch) -> None:
    """Supported Matplotlib versions that omit collections still fit their data."""
    with FFig(show=SHOW) as fig:
        fig.scatter([2, 6], [3, 9])
        axis = fig.current_axis

        def relim_without_collections() -> None:
            axis.dataLim.set_points(Bbox.null().get_points())

        monkeypatch.setattr(axis, "relim", relim_without_collections)
        fig.set_xlim()
        fig.set_ylim()

        np.testing.assert_allclose(axis.get_xlim(), [2, 6])
        np.testing.assert_allclose(axis.get_ylim(), [3, 9])
