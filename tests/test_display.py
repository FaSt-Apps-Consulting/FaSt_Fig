# Copyright (c) 2026 Fabian Stutzki
"""Verify which figures are displayed and when displaying waits."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest

from fast_fig import FFig

if TYPE_CHECKING:
    from collections.abc import Callable


@pytest.mark.parametrize("display", [lambda fig: fig.save(None), lambda fig: fig.show()])
@pytest.mark.parametrize("block", [False, True])
def test_constructor_block_applies_to_save_and_show(
    display: Callable[[FFig], None], *, block: bool
) -> None:
    """One setting decides whether either display method waits."""
    with FFig(block=block) as fig, patch("matplotlib.pyplot.show") as show:
        display(fig)
        show.assert_called_once_with(block=block)


@pytest.mark.parametrize("default", [False, True])
def test_block_override_applies_to_one_call(*, default: bool) -> None:
    """An explicit value wins once; omission inherits the figure default again."""
    with FFig(block=default) as fig, patch("matplotlib.pyplot.show") as show:
        fig.save(None, block=not default)
        fig.show(block=not default)
        fig.save(None)
    assert [call.kwargs["block"] for call in show.call_args_list] == [
        not default,
        not default,
        default,
    ]


def test_hidden_figures_never_block_by_default() -> None:
    """Batch scripts with show=False cannot stall on an inherited block."""
    with FFig(show=False, block=True) as fig, patch("matplotlib.pyplot.show") as show:
        fig.save(None)
        show.assert_not_called()
        fig.show()
        show.assert_called_once_with(block=False)


@pytest.mark.parametrize("closed", [False, True])
def test_window_backends_display_only_the_owned_figure(
    monkeypatch: pytest.MonkeyPatch, *, closed: bool
) -> None:
    """Non-blocking display opens one window; a closed figure stays closed."""
    with FFig() as shown, FFig() as other, patch("matplotlib.pyplot.show") as show:
        opened = []
        for fig in (shown, other):
            canvas = fig.handle_fig.canvas
            monkeypatch.setattr(canvas, "required_interactive_framework", "tk", raising=False)
            monkeypatch.setattr(canvas.manager, "show", lambda fig=fig: opened.append(fig))
        if closed:
            shown.close()

        shown.save(None)

        assert opened == ([] if closed else [shown])
        show.assert_not_called()
        shown.save(None, block=True)
        show.assert_called_once_with(block=True)


def test_invalid_block_is_rejected_before_layout() -> None:
    """Reject other truthy values in the constructor and in each call."""
    with pytest.raises(TypeError, match="block"):
        FFig(block=1)
    with FFig(show=False) as fig, patch.object(FFig, "set_parameters") as layout:
        with pytest.raises(TypeError, match="block"):
            fig.save(None, block="yes")
        with pytest.raises(TypeError, match="block"):
            fig.show(block=0)
        layout.assert_not_called()
