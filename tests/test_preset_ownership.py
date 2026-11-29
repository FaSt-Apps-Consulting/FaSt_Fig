# Copyright (c) 2023 Fabian Stutzki
"""Configuration ownership and precedence regressions through FFig."""

from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from fast_fig import FFig, FigPresets


@pytest.mark.parametrize("source", ["mapping", "file"])
def test_explicit_configuration_is_not_merged_with_ambient_files(
    source: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Explicit source configuration merges with built-ins, not working-directory files."""
    monkeypatch.chdir(tmp_path)
    Path("fast_fig_presets.yaml").write_text(
        "custom: {width: 8, height: 30}\nambient: {width: 9}\n", encoding="utf-8"
    )
    config_file = Path("explicit.json")
    config_file.write_text('{"custom": {"width": 6}}', encoding="utf-8")
    config = (
        FigPresets({"custom": {"width": 6}})
        if source == "mapping"
        else FigPresets.from_json(config_file)
    )

    with FFig("CUSTOM", presets=config, show=False) as fig:
        np.testing.assert_allclose(fig.handle_fig.get_size_inches() * 2.54, [6, 10])
        assert "ambient" not in fig.presets.templates
        assert fig.presets.templates["s"]["height"] == 8


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("fast_fig_presets.yaml", "s: {width: 7}"),
        ("fast_fig_presets.yml", "s: {width: 8}"),
        ("fast_fig_presets.json", '{"s": {"width": 9}}'),
    ],
)
def test_default_construction_ignores_ambient_files(
    filename: str, content: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Default construction never uses conventional filenames in the current directory."""
    monkeypatch.chdir(tmp_path)
    Path(filename).write_text(content, encoding="utf-8")

    with FFig("S", show=False) as fig:
        np.testing.assert_allclose(fig.handle_fig.get_size_inches() * 2.54, [10, 8])


def test_constructor_overrides_template_without_mutating_it() -> None:
    """Two figures can apply independent size and style overrides to one configuration."""
    supplied = {
        "custom": {"width": 7, "height": 6, "fontfamily": ["serif"], "fontsize": 10, "linewidth": 2}
    }
    before = deepcopy(supplied)
    config = FigPresets(supplied)

    with (
        FFig("custom", presets=config, width=12, fontsize=8, linewidth=4, show=False) as first,
        FFig("custom", presets=config, height=9, fontfamily="monospace", show=False) as second,
    ):
        np.testing.assert_allclose(first.handle_fig.get_size_inches() * 2.54, [12, 6])
        np.testing.assert_allclose(second.handle_fig.get_size_inches() * 2.54, [7, 9])
        assert first.plot([1, 2])[0].get_linewidth() == 4
        assert second.plot([1, 2])[0].get_linewidth() == 2
        assert first.current_axis.xaxis.label.get_fontsize() == 8
        assert second.current_axis.xaxis.label.get_fontsize() == 10
        assert first.current_axis.xaxis.label.get_fontfamily() == ["serif"]
        assert second.current_axis.xaxis.label.get_fontfamily() == ["monospace"]
        assert first.presets is second.presets is config
        assert config.templates["custom"] == {
            "width": 7,
            "height": 6,
            "fontfamily": ("serif",),
            "fontsize": 10,
            "linewidth": 2,
        }

    assert supplied == before


def test_runtime_palette_and_cycle_are_owned_by_each_figure() -> None:
    """Changing one figure's palette and cycle does not affect its peer or source."""
    config = FigPresets(
        {"colors": {"ink": [255, 0, 0]}, "color_seq": ["ink"], "linestyle_seq": ["--"]}
    )

    with FFig(presets=config, show=False) as first, FFig(presets=config, show=False) as second:
        first.colors["ink"][:] = [0, 1, 0]
        first.set_cycle(first.colors, ["ink"], [":"])
        first_line = first.plot([1, 2])[0]
        second_line = second.plot([1, 2])[0]

        np.testing.assert_allclose(np.asarray(first_line.get_color(), dtype=float), [0, 1, 0])
        np.testing.assert_allclose(np.asarray(second_line.get_color(), dtype=float), [1, 0, 0])
        assert first_line.get_linestyle() == ":"
        assert second_line.get_linestyle() == "--"
        np.testing.assert_allclose(second.colors["ink"], [1, 0, 0])
        assert config.colors["ink"] == (1, 0, 0)
        assert config.color_seq == ("ink",)
        assert config.linestyle_seq == ("--",)
