# Copyright (c) 2023 Fabian Stutzki
"""Tests for applying loaded presets and generating example files."""

from pathlib import Path

import numpy as np
import pytest

from fast_fig import FFig, FigPresets
from fast_fig.fig_presets import generate_file


@pytest.mark.parametrize("suffix", [".json", ".yaml", ".yml"])
def test_explicit_file_template_reaches_figure(suffix: str, tmp_path: Path) -> None:
    """An explicit loader applies file dimensions and line defaults to real plots."""
    path = tmp_path / f"config{suffix}"
    path.write_text('{"Paper": {"height": 5, "linewidth": 5}}', encoding="utf-8")
    load = FigPresets.from_json if suffix == ".json" else FigPresets.from_yaml

    with FFig("PAPER", presets=load(path), show=False) as fig:
        np.testing.assert_allclose(fig.figure.get_size_inches() * 2.54, [15, 5])
        assert fig.plot([1, 2])[0].get_linewidth() == 5


def test_explicit_color_order_reaches_successive_plots() -> None:
    """The configured sequence orders the colors of successive lines."""
    config = FigPresets(
        {
            "colors": {
                "orange": [255, 89, 27],
                "yellow": [200, 187, 8],
                "grey": [64, 64, 64],
            },
            "color_seq": ["yellow", "orange"],
        },
    )

    with FFig(presets=config, show=False) as fig:
        first = fig.plot([1, 2])[0]
        second = fig.plot([2, 1])[0]

        np.testing.assert_allclose(fig.colors["orange"], [1, 89 / 255, 27 / 255])
        np.testing.assert_allclose(
            np.asarray(first.get_color(), dtype=float), [200 / 255, 187 / 255, 8 / 255]
        )
        np.testing.assert_allclose(
            np.asarray(second.get_color(), dtype=float), [1, 89 / 255, 27 / 255]
        )


@pytest.mark.parametrize("suffix", [".json", ".yaml", ".yml"])
def test_generate_file_with_explicit_extension_writes_only_that_format(
    suffix: str, tmp_path: Path
) -> None:
    """An explicit format produces one loadable default example."""
    path = tmp_path / f"example{suffix}"
    load = FigPresets.from_json if suffix == ".json" else FigPresets.from_yaml

    generate_file(path)

    assert list(tmp_path.iterdir()) == [path]
    assert load(path) == FigPresets()
