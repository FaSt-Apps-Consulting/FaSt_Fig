# Copyright (c) 2026 Fabian Stutzki
"""Exercise native line-plot semantics at the FFig boundary."""

from datetime import date
from re import escape

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from fast_fig import FFig


def test_plot_looks_up_named_data_and_infers_label() -> None:
    """Named lookup preserves native line data and the inferred legend label."""
    data = {"distance": [1, 3, 9], "speed": [2, 4, 8]}
    (expected,) = Figure().subplots().plot("distance", "speed", data=data)

    with FFig(show=False) as fig:
        (line,) = fig.plot("distance", "speed", data=data)

        assert isinstance(line, Line2D)
        np.testing.assert_array_equal(line.get_xydata(), expected.get_xydata())
        assert line.get_label() == expected.get_label() == "speed"


def test_plot_routes_multiple_date_format_groups_as_one_native_call() -> None:
    """A matrix in the first native format group isn't a packed FFig dataset."""
    dates = np.array([date(2026, 10, day) for day in (1, 2, 4)])
    grouped_y = [[1, 10], [2, 20], [4, 40]]
    args = (grouped_y, "ro", dates, [7, 8, 9], "b--")
    expected = Figure().subplots().plot(*args)

    with FFig(show=False) as fig:
        actual = fig.plot(*args)

        for line, native in zip(actual, expected, strict=True):
            np.testing.assert_array_equal(line.get_xydata(), native.get_xydata())
            assert line.get_marker() == native.get_marker()
            assert line.get_linestyle() == native.get_linestyle()


def test_plot_with_only_named_data_does_not_draw_the_sample() -> None:
    """Supplying named data without coordinates follows native empty-call behavior."""
    data = {"speed": [2, 4, 8]}
    expected = Figure().subplots().plot(data=data)
    with FFig(show=False) as fig:
        assert fig.plot(data=data) == expected == []
        assert not fig.current_axis.lines


def test_plot_rejects_legacy_keyword_vector_with_positional_guidance() -> None:
    """The old keyword-vector form fails rather than silently drawing anything."""
    with FFig(show=False) as fig:
        with pytest.raises(TypeError, match="positional"):
            fig.plot(data=[2, 4, 8])
        assert not fig.current_axis.lines


@pytest.mark.parametrize(
    ("method", "dimension", "base", "subs", "nonpositive"),
    [("semilogx", "x", 2, [1.5], "mask"), ("semilogy", "y", 3, [2], "clip")],
)
def test_semilog_matches_native_data_and_scale(
    method: str, dimension: str, base: int, subs: list[float], nonpositive: str
) -> None:
    """Both log dimensions honor native scale options and named data together."""
    data = {"first": [-1, 1, base, base**2], "second": [-1, 1, base, base**2]}
    options = {"base": base, "subs": subs, "nonpositive": nonpositive}
    native = Figure().subplots()
    (expected,) = getattr(native, method)("first", "second", "m--", data=data, **options)

    with FFig(show=False) as fig:
        (line,) = getattr(fig, method)("first", "second", "m--", data=data, **options)

        np.testing.assert_array_equal(line.get_xydata(), expected.get_xydata())
        assert fig.last_color == expected.get_color() == "m"
        axis = getattr(fig.current_axis, f"{dimension}axis")
        native_axis = getattr(native, f"{dimension}axis")
        assert axis.get_scale() == native_axis.get_scale() == "log"
        np.testing.assert_allclose(
            axis.get_transform().transform([-1, 0, 1, base, base**2]),
            native_axis.get_transform().transform([-1, 0, 1, base, base**2]),
        )
        np.testing.assert_allclose(axis.get_minorticklocs(), native_axis.get_minorticklocs())


@pytest.mark.parametrize("method", ["semilogx", "semilogy"])
@pytest.mark.parametrize("options", [{"base": 1}, {"nonpositive": "invalid"}])
def test_semilog_rejects_invalid_scale_options_like_native(
    method: str, options: dict[str, int | str]
) -> None:
    """Malformed log options propagate the native failure before adding lines."""
    args = ([1, 2], [2, 4])
    with pytest.raises(ValueError, match=next(iter(options))) as expected:
        getattr(Figure().subplots(), method)(*args, **options)

    with FFig(show=False) as fig:
        with pytest.raises(ValueError, match=f"^{escape(str(expected.value))}$"):
            getattr(fig, method)(*args, **options)
        assert not fig.current_axis.lines


@pytest.mark.parametrize("method", ["plot", "semilogx", "semilogy", "loglog", "step"])
def test_line_methods_share_single_dataset_rules(method: str) -> None:
    """Vectors, matrices, and DataFrames mean the same in every line plot."""
    with FFig(show=False) as fig:
        draw = getattr(fig, method)
        (vector,) = draw([5, 6, 7], "r--")
        np.testing.assert_array_equal(vector.get_xydata(), [[0, 5], [1, 6], [2, 7]])
        assert (vector.get_color(), vector.get_linestyle()) == ("r", "--")

        matrix = draw([[1, 10, 100], [2, 20, 200]])
        assert [line.get_xydata().tolist() for line in matrix] == [
            [[1, 10], [2, 20]],
            [[1, 100], [2, 200]],
        ]
        frame = draw(pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=pd.Index([5, 6], name="t")))
        assert [line.get_label() for line in frame] == ["a", "b"]
        assert fig.get_xlabel() == "t"


def test_step_keeps_native_explicit_coordinates_and_position() -> None:
    """Explicit x/y and named data still follow Matplotlib."""
    with FFig(show=False) as fig:
        (line,) = fig.step([1, 2], [3, 4], where="mid")
        assert line.get_drawstyle() == "steps-mid"
        (named,) = fig.step("time", "speed", data={"time": [1, 2], "speed": [3, 4]})
        np.testing.assert_array_equal(named.get_xydata(), line.get_xydata())
        assert fig.step(pd.DataFrame()) == []
        with pytest.raises(TypeError):
            fig.step()
