# Copyright (c) 2023 Fabian Stutzki
"""Immutable figure presets, explicit file loaders, and example generation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, Self

import yaml

from ._preset_model import (
    FigTemplate,
    PresetValues,
    freeze_palette,
    require_mapping,
    resolve_presets,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from typing import TextIO

    from ._preset_model import Palette

__all__ = ["FigPresets", "FigTemplate", "generate_file"]

_BUILT_IN_COLORS: Final = {
    "blue": (33, 101, 146),
    "red": (218, 4, 19),
    "green": (70, 173, 52),
    "orange": (235, 149, 0),
    "yellow": (255, 242, 0),
    "grey": (64, 64, 64),
}
_BUILT_INS: Final = PresetValues(
    templates=MappingProxyType(
        {
            "m": FigTemplate(
                width=15, height=10, fontfamily="sans-serif", fontsize=12, linewidth=2
            ),
            "s": FigTemplate(width=10, height=8, fontfamily="sans-serif", fontsize=12, linewidth=2),
            "l": FigTemplate(
                width=20, height=15, fontfamily="sans-serif", fontsize=12, linewidth=3
            ),
            "ol": FigTemplate(width=8, height=6, fontfamily="serif", fontsize=9, linewidth=1),
            "oe": FigTemplate(width=12, height=8, fontfamily="serif", fontsize=10, linewidth=1),
            "square": FigTemplate(
                width=10, height=10, fontfamily="serif", fontsize=10, linewidth=1
            ),
        }
    ),
    colors=freeze_palette(_BUILT_IN_COLORS),
    color_seq=("blue", "red", "green", "orange"),
    linestyle_seq=("-", "--", ":", "-."),
    colormap="nipy_spectral",
)


def _default_document() -> dict[str, object]:
    return {
        "color_seq": list(_BUILT_INS.color_seq),
        "linestyle_seq": list(_BUILT_INS.linestyle_seq),
        "colormap": _BUILT_INS.colormap,
        **{name: dict(template) for name, template in _BUILT_INS.templates.items()},
        "colors": {name: list(color) for name, color in _BUILT_IN_COLORS.items()},
    }


def _read_document(path: Path, decode: Callable[[TextIO], object]) -> object:
    """Read an explicit file without changing native file-access errors."""
    with path.open(encoding="utf-8") as file:
        try:
            return decode(file)
        except (json.JSONDecodeError, yaml.YAMLError, UnicodeDecodeError) as error:
            msg = f"Invalid file format in '{path}': {error}"
            raise ValueError(msg) from error


@dataclass(frozen=True, slots=True)
class FigPresets:
    """Resolve a mapping into immutable figure configuration without file discovery."""

    _values: PresetValues

    def __init__(self, overrides: Mapping[str, object] | None = None) -> None:
        """Resolve optional overrides against the original built-in presets."""
        values = _BUILT_INS if overrides is None else resolve_presets(_BUILT_INS, overrides)
        object.__setattr__(self, "_values", values)

    @classmethod
    def from_json(cls, path: str | Path) -> Self:
        """Load a new configuration from the given JSON file."""
        path = Path(path)
        return cls(require_mapping(_read_document(path, json.load), f"Configuration in '{path}'"))

    @classmethod
    def from_yaml(cls, path: str | Path) -> Self:
        """Load a new configuration from the given YAML file."""
        path = Path(path)
        return cls(
            require_mapping(_read_document(path, yaml.safe_load), f"Configuration in '{path}'")
        )

    @property
    def templates(self) -> Mapping[str, FigTemplate]:
        """Return named templates indexed by their canonical lowercase names."""
        return self._values.templates

    @property
    def colors(self) -> Palette:
        """Return the normalized named RGB/RGBA palette."""
        return self._values.colors

    @property
    def color_seq(self) -> tuple[str, ...]:
        """Return the ordered names used in the color cycle."""
        return self._values.color_seq

    @property
    def linestyle_seq(self) -> tuple[str, ...]:
        """Return the ordered styles used in the linestyle cycle."""
        return self._values.linestyle_seq

    @property
    def colormap(self) -> str:
        """Return the name of the default colormap for color-mapped plots."""
        return self._values.colormap


def generate_file(filepath: str | Path = "fast_fig_presets_example") -> None:
    """Write built-in presets as a starting point for custom configuration.

    Parameters
    ----------
    filepath : str | Path, optional
        Base path for generated files, by default "fast_fig_presets_example".

    Notes
    -----
    If the provided filepath includes an extension (.yaml, .yml, or .json),
    only that format will be generated. Otherwise, write both YAML and JSON.
    Working-directory configuration does not affect the examples.

    """
    example_dict = _default_document()
    filepath = Path(filepath)

    suffix = filepath.suffix.lower()
    if suffix != ".json":
        yaml_path = filepath if suffix in (".yaml", ".yml") else filepath.with_suffix(".yaml")
        with yaml_path.open("w", encoding="utf-8") as file:
            yaml.dump(example_dict, file, sort_keys=False, indent=2)
    if suffix not in (".yaml", ".yml"):
        json_path = filepath if suffix == ".json" else filepath.with_suffix(".json")
        with json_path.open("w", encoding="utf-8") as file:
            json.dump(example_dict, file, indent=2)
