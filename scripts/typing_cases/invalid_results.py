# Copyright (c) 2026 Fabian Stutzki
"""Misuses of concrete owned results and raw handles (never executed)."""

from matplotlib.lines import Line2D

from fast_fig import FFig

fig = FFig()
fig.plot([1, 2]).set_label("line")  # expect: missing-attribute
fig.bar_plot([1, 2], [3, 4]).set_cmap("viridis")  # expect: missing-attribute
fig.pcolor([[1, 2], [3, 4]]).append(0)  # expect: missing-attribute
fig.colorbar().append(0)  # expect: missing-attribute
export_suffix = fig.save(None).suffix  # expect: missing-attribute
fig.clear().plot([1, 2])  # expect: missing-attribute
fig.current_axis.reshape(2, 2)  # expect: missing-attribute
fig.handle_plot.count(Line2D([], []))  # expect: missing-union-attribute
