# Copyright (c) 2026 Fabian Stutzki
"""Resolve export filenames and write a figure to each requested format."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence

    from matplotlib.figure import Figure

DEFAULT_DPI: Final = 300
_DEFAULT_SUFFIX: Final = ".png"
_LOGGER: Final = logging.getLogger(__name__)


def split_options(options: Sequence[int | str]) -> tuple[list[str], int | None]:
    """Separate positional formats from the DPI; the last integer wins."""
    suffixes: list[str] = []
    dpi: int | None = None
    for option in options:
        if isinstance(option, str):
            suffixes.append(option if option.startswith(".") else f".{option}")
        elif isinstance(option, int) and not isinstance(option, bool):
            dpi = option
        else:
            msg = f"Expected a format name or an integer DPI, got {option!r}"
            raise TypeError(msg)
    return suffixes, dpi


def export_paths(
    filename: Path,
    suffixes: Sequence[str],
    supported: Collection[str],
    *,
    keep_suffix: bool = False,
) -> list[Path]:
    """Return unique targets, treating an unsupported ending as part of the name.

    ``keep_suffix`` retains any ending, for callers choosing the encoding explicitly.
    """
    suffix = filename.suffix
    if suffix and (keep_suffix or suffix[1:].lower() in supported):
        stem = filename.stem
    else:
        reason = f"unsupported suffix {suffix!r}" if suffix else "no suffix"
        _LOGGER.warning("FFig: Filepath %s has %s, defaulting to .png!", filename, reason)
        stem, suffix = filename.name, _DEFAULT_SUFFIX
    return [filename.with_name(stem + ending) for ending in dict.fromkeys((suffix, *suffixes))]


def export_figure(
    figure: Figure,
    filename: str | Path,
    options: Sequence[int | str],
    *,
    transparent: bool | None,
    savefig_options: dict[str, float | str | bool],
) -> list[Path]:
    """Write every format in order, propagating the first failure."""
    suffixes, dpi = split_options(options)
    savefig_options.setdefault("dpi", DEFAULT_DPI)
    if dpi is not None:
        savefig_options["dpi"] = dpi
    paths = export_paths(
        Path(filename),
        suffixes,
        figure.canvas.get_supported_filetypes(),
        keep_suffix=savefig_options.get("format") is not None,
    )
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(path, transparent=transparent, **savefig_options)
    return paths
