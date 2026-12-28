# Copyright (c) 2026 Fabian Stutzki
"""Misuses of concrete owned results and raw handles (never executed)."""

from fast_fig import FFig

fig = FFig()
fig.plot([1, 2]).set_label("line")  # expect: missing-attribute
fig.pcolor([[1, 2], [3, 4]]).append(0)  # expect: missing-attribute
fig.colorbar().append(0)  # expect: missing-attribute
export_suffix = fig.save(None).suffix  # expect: missing-attribute
fig.clear().plot([1, 2])  # expect: missing-attribute
fig.ax.reshape(2, 2)  # expect: missing-attribute
fig.lines.set_label("line")  # expect: missing-attribute
fig.axes.set_title("title")  # expect: missing-attribute
