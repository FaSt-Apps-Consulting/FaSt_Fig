# Copyright (c) 2026 Fabian Stutzki
"""Public calls accepted by the consumer type checker (not executed)."""

from collections.abc import Mapping
from pathlib import Path
from typing import assert_type

import numpy as np
import numpy.typing as npt
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.collections import PathCollection, PolyCollection, QuadMesh
from matplotlib.colorbar import Colorbar
from matplotlib.colors import LogNorm
from matplotlib.container import BarContainer
from matplotlib.contour import QuadContourSet
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from fast_fig import FFig, FigPresets, FigTemplate
from fast_fig.fig_presets import FigPresets as ModuleFigPresets
from fast_fig.presets import FigPresets as LegacyFigPresets

x = [1.0, 2.0, 3.0]
y = np.array([1.0, 2.0, 3.0])
s = pd.Series([1.0, 2.0, 3.0])
df = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})
z = np.array([[0.1, 0.2], [0.3, 0.4], [0.5, 0.6]])

assert_type(ModuleFigPresets(), FigPresets)
assert_type(LegacyFigPresets(), FigPresets)
assert_type(FigPresets.from_json(Path("presets.json")), FigPresets)
assert_type(FigPresets.from_yaml("presets.yaml"), FigPresets)
fig = FFig(ncols=2, sharex="col", block=False, presets=FigPresets({"m": {"width": 18}}))
assert_type(fig.presets, FigPresets)
assert_type(fig.presets.templates["m"], FigTemplate)
assert_type(fig.presets.templates["m"].width, float)
assert_type(fig.presets.colors, Mapping[str, tuple[float, ...]])
assert_type(fig.presets.color_seq, tuple[str, ...])
assert_type(fig.presets.linestyle_seq, tuple[str, ...])
assert_type(fig.presets.colormap, str)
assert_type(fig.current_axis, Axes)
assert_type(fig.handle_fig, Figure)
assert_type(fig.handle_axis, Axes | npt.NDArray[np.object_])
assert_type(fig.handle_plot, list[Line2D] | None)
assert_type(fig.handle_bar, BarContainer | None)
assert_type(fig.handle_surface, QuadMesh | QuadContourSet | PathCollection | None)

with fig as active:
    assert_type(active, FFig)
    assert_type(active.plot(x), list[Line2D])
    active.plot(y)
    active.plot(s)
    active.plot(df)
    active.plot(x, y)
    active.plot(x, y, label="line", color=(0.1, 0.2, 0.3))
    assert_type(active.plot("x", "y", data={"x": x, "y": y}), list[Line2D])
    assert_type(active.semilogx(x, y, base=2, subs=[1.5], nonpositive="mask"), list[Line2D])
    assert_type(active.semilogy(x, y, base=3, subs=[2], nonpositive="clip"), list[Line2D])
    assert_type(active.loglog(df), list[Line2D])
    assert_type(active.step(df, where="mid"), list[Line2D])
    assert_type(active.bar_plot(x, y), BarContainer)
    assert_type(active.fill_between(x, y, 0.0, alpha=0.3), PolyCollection)
    surface = assert_type(active.pcolor(z, norm=LogNorm()), QuadMesh)
    assert_type(active.pcolor_log(z, vmin=1e-3, vmax=1.0), QuadMesh)
    assert_type(active.pcolor_square(z), QuadMesh)
    assert_type(active.contour(z, levels=[0.2, 0.5]), QuadContourSet)
    assert_type(active.scatter(x, y, c=s, s=np.arange(3)), PathCollection)
    assert_type(active.colorbar(mappable=surface, label="value"), Colorbar)
    assert_type(active.save(Path("plot.png"), 600, "pdf"), list[Path])
    assert_type(active.save(None, show=True, block=False), list[Path])
    assert_type(active.grid(visible=False, which="major", axis="x"), None)
    assert_type(active.set_xlim([0, 4]), None)
    assert_type(active.legend(), None)
    assert_type(active.set_current_axis(0), None)
    assert_type(active.next_axis(), None)
    assert_type(active.subplot(0), None)
    assert_type(active.cla(), None)
    assert_type(active.clear(), None)
    assert_type(active.clf(keep_observers=True), None)
    assert_type(active.show(block=False), None)
    assert_type(active.close(), None)

assert_type(fig.__exit__(None, None, None), None)
