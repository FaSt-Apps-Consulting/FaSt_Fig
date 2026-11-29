# Copyright (c) 2023 Fabian Stutzki
"""Compatibility imports for the canonical fast_fig.fig_presets module."""

from .fig_presets import FigPresets, generate_file
from .fig_presets import FigTemplate as Template

__all__ = ["FigPresets", "Template", "generate_file"]
