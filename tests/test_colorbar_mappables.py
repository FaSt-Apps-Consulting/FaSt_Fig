# Copyright (c) 2026 Fabian Stutzki
"""Exercise colorbar sources through FFig and native plotting calls."""

from __future__ import annotations

import gc
from typing import Literal, assert_never
from weakref import ref

import pytest
from matplotlib.artist import Artist
from matplotlib.contour import ContourSet
from matplotlib.figure import Figure
from numpy.testing import assert_array_equal

from fast_fig import FFig

DATA = ((1, 2), (3, 4))


def test_colorbar_infers_delegated_image() -> None:
    """A delegated image is usable without an explicit surface handle."""
    with FFig(show=False) as fig:
        image = fig.imshow(DATA)

        assert fig.colorbar().mappable is image


def test_colorbar_infers_discarded_delegated_contourf_after_gc() -> None:
    """The attached plot owns its native contour set even without a caller handle."""
    with FFig(show=False) as fig:
        source_ref = ref(fig.contourf(DATA, levels=[1, 2, 3, 4]))
        gc.collect()

        source = fig.colorbar().mappable

        assert isinstance(source, ContourSet)
        assert source is source_ref()


def test_removed_delegated_contourf_and_its_collections_are_collectable() -> None:
    """Removing the entire contour leaves no strong reference in plot history."""
    with FFig(show=False) as fig:
        source = fig.contourf(DATA, levels=[1, 2, 3, 4])
        source_ref = ref(source)
        refs = [] if isinstance(source, Artist) else [ref(part) for part in source.collections]
        source.remove()
        del source
        gc.collect()

        assert source_ref() is None
        assert all(part_ref() is None for part_ref in refs)


def test_colorbar_recovers_surface_when_returning_to_subplot() -> None:
    """The latest explicit surface on another subplot cannot hide the selected one."""
    with FFig(ncols=2, show=False) as fig:
        left = fig.pcolor(DATA)
        fig.subplot(1)
        fig.pcolor([[10, 20], [30, 40]])
        fig.subplot(0)

        assert fig.colorbar().mappable is left


@pytest.mark.parametrize("kind", ["contour", "pcolormesh", "hist2d"])
def test_colorbar_infers_original_native_result(
    kind: Literal["contour", "pcolormesh", "hist2d"],
) -> None:
    """Use the native contour itself or the mesh embedded in a histogram result."""
    with FFig(show=False) as fig:
        fig.pcolor(DATA)
        match kind:
            case "contour":
                source = fig.contour(DATA, levels=[1.5, 2.5, 3.5])
            case "pcolormesh":
                source = fig.pcolormesh(DATA)
            case "hist2d":
                _, _, _, source = fig.hist2d([1, 2, 3], [2, 1, 3], bins=2)
            case unreachable:
                assert_never(unreachable)

        assert fig.colorbar().mappable is source


@pytest.mark.parametrize("positional", [True, False], ids=["positional", "keyword"])
def test_explicit_raw_mappable_overrides_history_with_cax(*, positional: bool) -> None:
    """A raw artist can be selected without replacing the tracked default."""
    with FFig(ncols=2, show=False) as fig:
        tracked = fig.pcolor(DATA)
        raw = fig.current_axis.imshow(DATA)
        cax = fig.handle_fig.axes[1]

        bar = fig.colorbar(cax, mappable=raw) if positional else fig.colorbar(cax=cax, mappable=raw)

        assert bar.ax is cax
        assert bar.mappable is raw
        assert fig.colorbar().mappable is tracked


@pytest.mark.parametrize("kind", ["image", "contour"])
def test_removed_mappable_falls_back_without_changing_last_color(
    kind: Literal["image", "contour"],
) -> None:
    """Removing the newest result must not use its stale native handle."""
    with FFig(show=False) as fig:
        older = fig.imshow(DATA)
        match kind:
            case "image":
                newest = fig.imshow(DATA)
            case "contour":
                newest = fig.contour(DATA, levels=[1.5, 2.5, 3.5])
            case unreachable:
                assert_never(unreachable)
        fig.plot([2, 1], color="purple")
        if isinstance(newest, Artist):
            newest.remove()
        else:
            # Matplotlib 3.7 exposes the contour through its constituent collections.
            for member in newest.collections:
                member.remove()

        assert fig.colorbar().mappable is older
        assert_array_equal(fig.last_color, "purple")


@pytest.mark.parametrize(
    "state", ["other_subplot", "other_figure", "detached", "moved", "raw_axis_clear", "malformed"]
)
def test_explicit_invalid_source_never_adds_colorbar_axes(
    state: Literal[
        "other_subplot", "other_figure", "detached", "moved", "raw_axis_clear", "malformed"
    ],
) -> None:
    """Reject invalid explicit sources rather than silently using a valid fallback."""
    with FFig(ncols=2, show=False) as fig:
        fig.pcolor(DATA)
        axis = fig.current_axis
        sibling = fig.handle_fig.axes[1]
        match state:
            case "other_subplot":
                source = sibling.imshow(DATA)
            case "other_figure":
                source = Figure().subplots().imshow(DATA)
            case "detached":
                source = axis.imshow(DATA)
                source.remove()
            case "moved":
                source = fig.imshow(DATA)
                source.remove()
                sibling.add_image(source)
            case "raw_axis_clear":
                source = axis.imshow(DATA)
                axis.clear()
            case "malformed":
                (source,) = axis.plot([1, 2])
            case unreachable:
                assert_never(unreachable)
        axes = fig.handle_fig.axes

        with pytest.raises(ValueError, match="live mappable"):
            fig.colorbar(mappable=source)

        assert fig.handle_fig.axes == axes
        if state == "moved":
            assert fig.colorbar().mappable is fig.handle_surface


def test_removed_mappable_and_rebuilt_axis_are_collectable() -> None:
    """Neither the result history nor the colorbar bookkeeping owns native plots."""
    with FFig(show=False) as fig:
        image = fig.imshow(DATA)
        image_ref = ref(image)
        image.remove()
        del image
        gc.collect()
        assert image_ref() is None

        fig.imshow(DATA)
        bar_ref = ref(fig.colorbar())
        axis_ref = ref(fig.current_axis)
        assert fig.clear() is None
        gc.collect()

        assert axis_ref() is None
        assert bar_ref() is None
