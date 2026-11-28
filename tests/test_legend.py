# Copyright (c) 2023 Fabian Stutzki
"""Tests for legends across plot types."""

from __future__ import annotations

import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.lines import Line2D

from fast_fig import FFig


@pytest.mark.parametrize(
    "plot_methods",
    [
        ("plot",),
        ("scatter",),
        ("bar_plot",),
        ("plot", "scatter", "bar_plot"),
    ],
    ids=["line", "scatter", "bar", "mixed"],
)
@pytest.mark.parametrize("labeled", [True, False], ids=["labeled", "unlabeled"])
def test_legend_displays_plot_labels(plot_methods: tuple[str, ...], *, labeled: bool) -> None:
    """Render all labeled entries and omit legends for unlabeled plots."""
    with FFig(show=False) as fig:
        expected_labels = []
        for method_name in plot_methods:
            plot = getattr(fig, method_name)
            for label, x, y in [
                ("C1", [1, 2, 3, 1], [4, 2, 1, 2]),
                ("C2", [2, 1, 3, 1], [3, 2, 1, 1]),
            ]:
                entry_label = f"{method_name} {label}" if labeled else ""
                plot(x, y, label=entry_label)
                if labeled:
                    expected_labels.append(entry_label)

        fig.legend()

        axis = fig.current_axis
        assert axis is not None
        legend = axis.get_legend()
        FigureCanvasAgg(fig.handle_fig).draw()
        if labeled:
            assert legend is not None
            assert legend.get_visible()
            assert [text.get_text() for text in legend.get_texts()] == expected_labels
        else:
            assert legend is None


@pytest.mark.parametrize("method_name", ["plot", "scatter", "bar_plot", "errorbar", "stem"])
def test_legend_relabels_whole_dataset(method_name: str) -> None:
    """A string is one label, including for container-based plots."""
    with FFig(show=False) as fig:
        getattr(fig, method_name)([1, 2, 3], [4, 5, 6])

        fig.legend(labels="Series")

        legend = fig.current_axis.get_legend()
        assert legend is not None
        assert [text.get_text() for text in legend.get_texts()] == ["Series"]
        handles, labels = fig.legend_entries()
        assert len(handles) == fig.legend_count() == 1
        assert labels == fig.get_all_labels() == ["Series"]


def test_mixed_legend_uses_native_order_and_counts_containers_once() -> None:
    """All legend helpers share native ordering and dataset grouping."""
    with FFig(show=False) as fig:
        fig.bar_plot([1, 2, 3], [3, 4, 5], label="bars")
        fig.scatter([1, 2], [2, 3], label="scatter")
        fig.plot([1, 2], [4, 5], label="line")

        fig.legend(labels=["points", "curve", "columns"])

        legend = fig.current_axis.get_legend()
        assert legend is not None
        expected = ["points", "curve", "columns"]
        assert [text.get_text() for text in legend.get_texts()] == expected
        assert fig.legend_count() == 3
        assert fig.legend_entries()[1] == fig.get_all_labels() == expected


@pytest.mark.parametrize("labels", [[], ["one"], ["one", "two", "three"]])
def test_legend_rejects_label_count_before_mutating(labels: list[str]) -> None:
    """A mismatched label list cannot partially rename the datasets."""
    with FFig(show=False) as fig:
        fig.plot([1, 2], label="original")
        fig.scatter([1, 2], [2, 3], label="points")

        with pytest.raises(ValueError, match="2 legend labels"):
            fig.legend(labels=labels)

        assert fig.legend_entries()[1] == ["original", "points"]
        assert fig.current_axis.get_legend() is None


def test_explicit_handles_and_positional_labels_reach_native_legend() -> None:
    """Native explicit legend forms work without labeled data on the axes."""
    with FFig(show=False) as fig:
        proxy = Line2D([], [], color="red")

        fig.legend(handles=[proxy], labels="Proxy")

        legend = fig.current_axis.get_legend()
        assert legend is not None
        assert [text.get_text() for text in legend.get_texts()] == ["Proxy"]
        fig.legend([proxy], ["Positional"])
        legend = fig.current_axis.get_legend()
        assert legend is not None
        assert [text.get_text() for text in legend.get_texts()] == ["Positional"]


def test_legend_removes_stale_display_when_all_entries_are_hidden() -> None:
    """Rebuilding an empty legend cannot leave obsolete visible labels."""
    with FFig(show=False) as fig:
        fig.plot([1, 2], label="visible")
        fig.legend()

        fig.legend(labels="_hidden")

        assert fig.legend_entries()[1] == []
        assert fig.current_axis.get_legend() is None
