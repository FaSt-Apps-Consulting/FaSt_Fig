# Copyright (c) 2023 Fabian Stutzki
"""Validated preset values and their inheritance and freezing rules."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from math import isfinite
from numbers import Real
from types import MappingProxyType

from ._palette import (
    ColorValidationError,
    colormap_name,
    linestyle_cycle,
    missing_cycle_colors,
    normalize_palette,
)

type TemplateField = float | str | tuple[str, ...]
type Palette = Mapping[str, tuple[float, ...]]


@dataclass(frozen=True, slots=True, eq=False)
class FigTemplate(Mapping[str, TemplateField]):
    """Read-only mapping with typed field access for figure construction."""

    width: float
    height: float
    fontfamily: str | tuple[str, ...]
    fontsize: float
    linewidth: float

    def __getitem__(self, key: str) -> TemplateField:
        match key:
            case "width":
                return self.width
            case "height":
                return self.height
            case "fontfamily":
                return self.fontfamily
            case "fontsize":
                return self.fontsize
            case "linewidth":
                return self.linewidth
            case _:
                raise KeyError(key)

    def __iter__(self) -> Iterator[str]:
        return iter(self.__dataclass_fields__)

    def __len__(self) -> int:
        return len(self.__dataclass_fields__)


@dataclass(frozen=True, slots=True)
class PresetValues:
    """A fully resolved snapshot of the public configuration sections."""

    templates: Mapping[str, FigTemplate]
    colors: Palette
    color_seq: tuple[str, ...]
    linestyle_seq: tuple[str, ...]
    colormap: str


def require_mapping(value: object, field: str) -> Mapping[str, object]:
    """Check the shape and keys of an untrusted configuration mapping."""
    if not isinstance(value, Mapping):
        msg = f"{field} must be a mapping, got {value!r}"
        raise TypeError(msg)
    for key in value:
        if not isinstance(key, str):
            msg = f"{field} names must be strings, got {key!r}"
            raise TypeError(msg)
    return value


def _strings(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        msg = f"{field} must be a sequence of strings, got {value!r}"
        raise TypeError(msg)
    if not value:
        msg = f"{field} cannot be empty: {value!r}"
        raise ValueError(msg)
    result: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str):
            msg = f"{field}[{index}] must be a string, got {item!r}"
            raise TypeError(msg)
        result.append(str(item))
    return tuple(result)


def _font_family(value: object, field: str) -> str | tuple[str, ...]:
    if isinstance(value, str):
        if value.strip():
            return str(value)
    else:
        families = _strings(value, field)
        if all(family.strip() for family in families):
            return families
    msg = f"{field} requires nonblank font family names, got {value!r}"
    raise ValueError(msg)


def finite_number(value: object, field: str) -> float:
    """Parse a finite real number without accepting booleans."""
    if not isinstance(value, Real) or isinstance(value, bool):
        msg = f"{field} must be a real number, got {value!r}"
        raise TypeError(msg)
    try:
        number = float(value)
    except OverflowError as error:
        msg = f"{field} must be finite, got {value!r}"
        raise ValueError(msg) from error
    if not isfinite(number):
        msg = f"{field} must be finite, got {value!r}"
        raise ValueError(msg)
    return number


def _number(value: object, field: str, *, allow_zero: bool = False) -> float:
    number = finite_number(value, field)
    if number < 0 or (number == 0 and not allow_zero):
        expected = "nonnegative" if allow_zero else "positive"
        msg = f"{field} must be finite and {expected}, got {value!r}"
        raise ValueError(msg)
    return number


def resolve_template(
    base: FigTemplate, override: Mapping[str, object], *, name: str = ""
) -> FigTemplate:
    """Apply template fields using the same validation for files and constructor overrides."""
    for key, value in override.items():
        field = f"{name}.{key}" if name else key
        match key:
            case "width":
                base = replace(base, width=_number(value, field))
            case "height":
                base = replace(base, height=_number(value, field))
            case "fontfamily":
                base = replace(base, fontfamily=_font_family(value, field))
            case "fontsize":
                base = replace(base, fontsize=_number(value, field))
            case "linewidth":
                base = replace(base, linewidth=_number(value, field, allow_zero=True))
            case _:
                msg = f"Unknown template field {field}: {value!r}"
                raise ValueError(msg)
    return base


def freeze_palette(raw_colors: Mapping[str, object]) -> Palette:
    """Reuse runtime RGB/RGBA normalization without exposing mutable arrays."""
    return MappingProxyType(
        {
            str(name): tuple(map(float, color))
            for name, color in normalize_palette(raw_colors).items()
        }
    )


def resolve_presets(built_ins: PresetValues, overrides: Mapping[str, object]) -> PresetValues:
    """Resolve template inheritance and replacement sections before freezing."""
    sections: dict[str, object] = {}
    names: dict[str, str] = {}
    for original, value in require_mapping(overrides, "Preset configuration").items():
        name = original.lower()
        if name in names:
            msg = f"Preset names {names[name]!r} and {original!r} collide as {name!r}"
            raise ValueError(msg)
        names[name] = original
        sections[name] = value
    if "linewidth_seq" in sections:
        msg = f"linewidth_seq is unsupported: {sections['linewidth_seq']!r}"
        raise ValueError(msg)

    colors = built_ins.colors
    if "colors" in sections:
        colors = freeze_palette(require_mapping(sections.pop("colors"), "colors"))
    color_seq = _strings(sections.pop("color_seq", built_ins.color_seq), "color_seq")
    missing = missing_cycle_colors(colors, color_seq)
    if missing:
        msg = f"color_seq references colors not in the palette: {missing!r}"
        raise ColorValidationError(msg)
    styles = _strings(sections.pop("linestyle_seq", built_ins.linestyle_seq), "linestyle_seq")
    try:
        linestyle_cycle(styles)
    except ValueError as error:
        msg = f"Invalid linestyle_seq {styles!r}: {error}"
        raise ColorValidationError(msg) from error

    colormap = colormap_name(sections.pop("colormap", built_ins.colormap))

    templates = dict(built_ins.templates)
    medium = built_ins.templates["m"]
    for name, values in sections.items():
        templates[name] = resolve_template(
            built_ins.templates.get(name, medium), require_mapping(values, name), name=name
        )
    return PresetValues(MappingProxyType(templates), colors, color_seq, styles, colormap)
