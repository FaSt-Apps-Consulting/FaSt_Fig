# Copyright (c) 2023 Fabian Stutzki
"""Configuration ownership and precedence regressions."""

from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from fast_fig import FFig
from fast_fig.presets import DEFAULT_PRESETS, define_presets, fill_preset, load_config


@pytest.fixture(autouse=True)
def isolated_config_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exclude ambient configuration from ownership tests."""
    monkeypatch.chdir(tmp_path)


def test_returned_defaults_are_independent() -> None:
    """Editing one result cannot affect defaults or another result."""
    before = deepcopy(DEFAULT_PRESETS)
    first = define_presets()
    second = define_presets()

    first["m"]["width"] = 99
    first["colors"]["blue"][0] = 0
    first["color_seq"].append("grey")
    first["linestyle_seq"].append("")

    assert before == DEFAULT_PRESETS
    assert second == before


def test_caller_configuration_is_independent() -> None:
    """Filling and editing presets never modifies caller-owned nested values."""
    supplied = {"custom": {"width": 7}, "colors": {"accent": [255, 0, 0]}}
    before = deepcopy(supplied)

    result = define_presets(supplied)
    assert supplied == before
    result["custom"]["width"] = 20
    result["colors"]["accent"][0] = 0

    assert supplied == before
    supplied["custom"]["width"] = 3
    assert result["custom"]["width"] == 20


def test_fill_preset_returns_independent_values() -> None:
    """The public completion helper leaves inputs untouched."""
    supplied = {"fontfamily": ["serif"]}

    result = fill_preset(supplied)
    result["fontfamily"].append("monospace")

    assert supplied == {"fontfamily": ["serif"]}
    assert result["width"] == 15


@pytest.mark.parametrize("source", ["mapping", "file"])
def test_explicit_presets_override_discovery(source: str, tmp_path: Path) -> None:
    """Explicit entries replace ambient entries; unrelated templates survive."""
    (tmp_path / "fast_fig_presets.yaml").write_text(
        "custom: {width: 8, height: 30}\nambient: {width: 9}\n", encoding="utf-8"
    )
    explicit = {"custom": {"width": 6}}
    config_file = tmp_path / "explicit.json"
    config_file.write_text('{"custom": {"width": 6}}', encoding="utf-8")

    result = define_presets(explicit if source == "mapping" else config_file)

    assert result["custom"]["width"] == 6
    assert result["custom"]["height"] == 10
    assert result["ambient"]["width"] == 9
    assert result["s"]["height"] == 8


@pytest.mark.parametrize(
    ("filenames", "width"),
    [
        (("fast_fig_presets.yaml", "fast_fig_presets.yml", "fast_fig_presets.json"), 7),
        (("fast_fig_presets.yml", "fast_fig_presets.json"), 8),
        (("fast_fig_presets.json",), 9),
    ],
)
def test_first_discovered_file_wins(filenames: tuple[str, ...], width: int, tmp_path: Path) -> None:
    """Discovery selects one file rather than combining competing files."""
    content = {
        "fast_fig_presets.yaml": "custom: {width: 7}",
        "fast_fig_presets.yml": "custom: {width: 8}",
        "fast_fig_presets.json": '{"custom": {"width": 9}}',
    }
    for name in filenames:
        (tmp_path / name).write_text(content[name], encoding="utf-8")

    assert define_presets()["custom"]["width"] == width


def test_constructor_overrides_template_without_mutating_it() -> None:
    """Explicit dimensions reach the real figure while presets remain reusable."""
    supplied = {"custom": {"width": 7, "height": 6}}
    before = deepcopy(supplied)

    with FFig("custom", presets=supplied, width=12) as fig:
        np.testing.assert_allclose(fig.handle_fig.get_size_inches() * 2.54, [12, 6])
        assert fig.presets["custom"]["width"] == 7
        fig.presets["custom"]["height"] = 20

    assert supplied == before


@pytest.mark.parametrize("content", ["null", "[]", '"text"', "3"])
@pytest.mark.parametrize("suffix", [".json", ".yaml"])
def test_configuration_requires_mapping(content: str, suffix: str, tmp_path: Path) -> None:
    """Invalid document roots fail at loading rather than during template lookup."""
    config = tmp_path / f"invalid{suffix}"
    config.write_text(content, encoding="utf-8")

    with pytest.raises(TypeError, match="must be a dictionary"):
        load_config(config)


def test_template_requires_mapping() -> None:
    """A sequence cannot masquerade as a named template."""
    with pytest.raises(TypeError, match="Preset must be a dictionary"):
        define_presets({"custom": ["width", 5]})
