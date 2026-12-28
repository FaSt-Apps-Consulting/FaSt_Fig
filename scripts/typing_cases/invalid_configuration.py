# Copyright (c) 2026 Fabian Stutzki
"""Invalid constructor and configuration operations (never executed)."""

from pathlib import Path

from fast_fig import FFig, FigPresets

FFig(presets={"m": {"width": 18}})  # expect: invalid-argument-type
FFig(presets=Path("presets.yaml"))  # expect: invalid-argument-type
FFig(nrows="two")  # expect: invalid-argument-type
FFig(sharex="diagonal")  # expect: invalid-argument-type
FFig(width="wide")  # expect: invalid-argument-type
FFig(show="yes")  # expect: invalid-argument-type
FFig(block="yes")  # expect: invalid-argument-type

fig = FFig()
fig.save(None, show="yes")  # expect: invalid-argument-type
fig.presets = FigPresets()  # expect: invalid-assignment
fig.presets.color_seq = ("red",)  # expect: invalid-assignment
fig.presets.colors["blue"] = (0.0, 0.0, 1.0)  # expect: invalid-assignment
fig.presets.templates["m"]["width"] = 18.0  # expect: invalid-assignment
fig.presets.templates["m"].width = 18.0  # expect: invalid-assignment
fig.index = 1  # expect: invalid-assignment
fig.axes = ()  # expect: invalid-assignment
