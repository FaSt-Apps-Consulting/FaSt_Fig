# Copyright (c) 2026 Fabian Stutzki
"""Verify that outdated or misspelled attributes fail with guidance."""

import pytest

from fast_fig import FFig


@pytest.mark.parametrize(
    ("name", "replacement"),
    [
        ("current_axis", "ax"),
        ("handle_fig", "figure"),
        ("handle_plot", "lines"),
        ("handle_surface", "returned by"),
        ("logger", "getLogger"),
        ("subplot_index", "index"),
        ("bar_plot", "bar"),
    ],
)
def test_removed_attributes_name_their_replacement(name: str, replacement: str) -> None:
    """Reading and assigning an old name both explain the migration."""
    with FFig(show=False) as fig:
        with pytest.raises(AttributeError, match=rf"{name} was removed; use .*{replacement}"):
            getattr(fig, name)
        with pytest.raises(AttributeError, match=rf"{name} was removed"):
            setattr(fig, name, None)


def test_assignment_without_effect_is_rejected() -> None:
    """A misspelled or forwarded name must not be stored silently."""
    with FFig(show=False) as fig:
        with pytest.raises(AttributeError, match=r"use set_xlim\(\.\.\.\)"):
            fig.xlim = (0, 5)
        with pytest.raises(AttributeError, match="no attribute 'typo'"):
            fig.typo = 3
        assert not hasattr(fig, "typo")


def test_completion_lists_owned_and_forwarded_names() -> None:
    """Interactive completion includes methods that FFig only forwards."""
    with FFig(show=False) as fig:
        assert {"plot", "save", "scatter", "contour", "set_xlabel", "suptitle"} <= set(dir(fig))
