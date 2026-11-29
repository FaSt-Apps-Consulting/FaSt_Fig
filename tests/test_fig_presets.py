# Copyright (c) 2023 Fabian Stutzki
"""Public value and file-loading contracts for FigPresets."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pytest

from fast_fig.fig_presets import FigPresets, generate_file

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


def test_partial_templates_inherit_their_original_built_in_values() -> None:
    """A medium override never propagates to small or newly named templates."""
    presets = FigPresets({"M": {"width": 25}, "S": {"fontsize": 10}, "Poster": {"height": 30}})

    assert presets.templates["m"]["width"] == 25
    assert presets.templates["s"] == {
        "width": 10,
        "height": 8,
        "fontfamily": "sans-serif",
        "fontsize": 10,
        "linewidth": 2,
    }
    assert presets.templates["poster"]["width"] == 15
    assert presets.templates["poster"]["height"] == 30
    assert FigPresets().templates["m"]["width"] == 15


def test_replacement_palette_and_cycles_resolve_together() -> None:
    """Explicit sections replace defaults rather than appending or merging."""
    presets = FigPresets(
        {
            "colors": {"ink": [255, 128, 0, 0.5], "accent": "#0080ff80"},
            "color_seq": ["accent", "ink"],
            "linestyle_seq": ["dotted"],
        }
    )

    assert presets.colors == {
        "ink": (1.0, 128 / 255, 0.0, 0.5),
        "accent": (0.0, 128 / 255, 1.0, 128 / 255),
    }
    assert presets.color_seq == ("accent", "ink")
    assert presets.linestyle_seq == ("dotted",)


@pytest.mark.parametrize("field", ["templates", "colors", "color_seq", "linestyle_seq"])
def test_inspection_properties_reject_assignment(field: str) -> None:
    """Reject writes to the public properties themselves."""
    presets = FigPresets()

    with pytest.raises((AttributeError, TypeError)):
        setattr(presets, field, None)


@pytest.mark.parametrize(
    ("path", "key", "value"),
    [
        (("templates",), "s", {}),
        (("templates", "s"), "width", 100),
        (("templates", "s", "fontfamily"), 0, "sans-serif"),
        (("colors",), "blue", (0.0, 0.0, 0.0)),
        (("colors", "blue"), 0, 0.0),
        (("color_seq",), 0, "grey"),
        (("linestyle_seq",), 0, ":"),
    ],
)
def test_nested_values_reject_item_assignment(
    path: tuple[str, ...], key: str | int, value: object
) -> None:
    """Reject writes at every nesting level, even on a temporary view."""
    presets = FigPresets({"s": {"fontfamily": ["serif", "monospace"]}})
    target = getattr(presets, path[0])
    for name in path[1:]:
        target = target[name]

    with pytest.raises(TypeError):
        target[key] = value


def test_caller_inputs_are_independent_of_the_resolved_configuration() -> None:
    """Neither construction nor subsequent caller mutations alter the other owner."""
    families = ["serif", "monospace"]
    template = {"fontfamily": families}
    color = np.array([255.0, 128.0, 0.0])
    palette = {"ink": color}
    names = ["ink"]
    styles = ["--"]
    overrides = {"s": template, "colors": palette, "color_seq": names, "linestyle_seq": styles}

    presets = FigPresets(overrides)

    assert template == {"fontfamily": ["serif", "monospace"]}
    np.testing.assert_array_equal(color, [255.0, 128.0, 0.0])
    assert names == ["ink"]
    assert styles == ["--"]
    families.clear()
    template.clear()
    color[:] = 0
    palette.clear()
    names.clear()
    styles.clear()
    overrides.clear()
    assert presets.templates["s"]["fontfamily"] == ("serif", "monospace")
    assert presets.colors == {"ink": (1.0, 128 / 255, 0.0)}
    assert presets.color_seq == ("ink",)
    assert presets.linestyle_seq == ("--",)


@pytest.mark.parametrize(
    ("overrides", "error", "field"),
    [
        ([], TypeError, "configuration.*mapping"),
        ({1: {}}, TypeError, "name.*string"),
        ({"m": []}, TypeError, "m.*mapping"),
        ({"s": {"dpi": 72}}, ValueError, r"s\.dpi"),
        ({"s": {"width": "10"}}, TypeError, r"s\.width.*number"),
        ({"s": {"width": False}}, TypeError, r"s\.width.*number"),
        ({"s": {"width": 10**400}}, ValueError, r"s\.width"),
        ({"s": {"height": float("inf")}}, ValueError, r"s\.height.*inf"),
        ({"s": {"width": -1}}, ValueError, r"s\.width.*-1"),
        ({"s": {"fontsize": 0}}, ValueError, r"s\.fontsize.*0"),
        ({"s": {"linewidth": -1}}, ValueError, r"s\.linewidth.*-1"),
        ({"s": {"fontfamily": 1}}, TypeError, r"s\.fontfamily.*string"),
        ({"s": {"fontfamily": [1]}}, TypeError, r"s\.fontfamily.*string"),
        ({"s": {"fontfamily": [" "]}}, ValueError, r"s\.fontfamily"),
        ({"s": {"fontfamily": []}}, ValueError, r"s\.fontfamily"),
        ({"S": {}, "s": {}}, ValueError, r"'S'.*'s'"),
        ({"COLORS": {}, "colors": {}}, ValueError, "'COLORS'.*'colors'"),
        ({"LineWidth_Seq": ["-"]}, ValueError, "linewidth_seq.*unsupported"),
        ({"colors": []}, TypeError, "colors.*mapping"),
        ({"colors": {1: "red"}}, TypeError, "colors.*string"),
        ({"colors": {"ink": [256, 0, 0]}, "color_seq": ["ink"]}, ValueError, "colors.*ink"),
        ({"colors": {"ink": "red"}}, ValueError, "color_seq.*blue"),
        ({"color_seq": ["blue", "missing"]}, ValueError, "color_seq.*missing"),
        ({"color_seq": []}, ValueError, "color_seq"),
        ({"color_seq": "blue"}, TypeError, "color_seq.*sequence"),
        ({"color_seq": [True]}, TypeError, "color_seq.*string"),
        ({"linestyle_seq": []}, ValueError, "linestyle_seq"),
        ({"linestyle_seq": ["wavy"]}, ValueError, "linestyle_seq.*wavy"),
    ],
)
def test_invalid_overrides_report_the_offending_field(
    overrides: Mapping[str, object], error: type[Exception], field: str
) -> None:
    """Reject malformed sections and entries before any figure is constructed."""
    with pytest.raises(error, match=field):
        FigPresets(overrides)


def test_loaders_give_equivalent_snapshots_and_require_explicit_reload(tmp_path: Path) -> None:
    """File updates affect only snapshots loaded after the update."""
    json_file = tmp_path / "example.json"
    yaml_file = tmp_path / "example.yaml"
    json_file.write_text('{"S":{"width":7},"poster":{"fontfamily":["serif"]}}', encoding="utf-8")
    yaml_file.write_text("S: {width: 7}\nposter: {fontfamily: [serif]}\n", encoding="utf-8")

    json_presets = FigPresets.from_json(str(json_file))
    yaml_presets = FigPresets.from_yaml(yaml_file)

    assert json_presets == yaml_presets
    assert yaml_presets.templates["s"]["width"] == 7
    yaml_file.write_text("s: {width: 9}\n", encoding="utf-8")
    assert yaml_presets.templates["s"]["width"] == 7
    assert FigPresets.from_yaml(yaml_file).templates["s"]["width"] == 9


@pytest.mark.parametrize(
    ("loader", "suffix", "malformed"),
    [(FigPresets.from_json, "json", '{"s":'), (FigPresets.from_yaml, "yaml", "s: [")],
)
def test_file_loaders_distinguish_access_syntax_and_shape_errors(
    loader: Callable[[Path], FigPresets], suffix: str, malformed: str, tmp_path: Path
) -> None:
    """Keep native I/O errors separate from syntax and document root diagnostics."""
    path = tmp_path / f"broken.{suffix}"
    with pytest.raises(FileNotFoundError):
        loader(path)
    with pytest.raises(IsADirectoryError):
        loader(tmp_path)
    path.write_text(malformed, encoding="utf-8")
    with pytest.raises(ValueError, match=path.name) as syntax_error:
        loader(path)
    assert syntax_error.value.__cause__ is not None
    for invalid_root in ("null", "[]", "3"):
        path.write_text(invalid_root, encoding="utf-8")
        with pytest.raises(TypeError, match=rf"{path.name}.*mapping"):
            loader(path)


def test_defaults_and_generated_examples_ignore_ambient_configuration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An ambient preset cannot leak into defaults or generated example files."""
    monkeypatch.chdir(tmp_path)
    Path("fast_fig_presets.yaml").write_text("s: {width: 999}\n", encoding="utf-8")

    defaults = FigPresets()
    generate_file("example")

    assert defaults.templates["s"]["width"] == 10
    assert FigPresets.from_yaml("example.yaml") == defaults
    assert FigPresets.from_json("example.json") == defaults
