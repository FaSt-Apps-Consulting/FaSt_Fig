# Copyright (c) 2023 Fabian Stutzki
"""Tests for save function of FaSt Fig."""

# %%
import logging
import re
from pathlib import Path
from unittest.mock import call, patch

import matplotlib.pyplot as plt
import pytest

from fast_fig import FFig, class_ffig

# %%

SHOW = False  # True requires manual closing of windows


def test_save_png(tmpdir: str) -> None:
    """Save a PNG figure."""
    test_file = Path(tmpdir) / "test_save.png"
    fig = FFig(show=SHOW)
    fig.plot()
    fig.save(test_file)
    fig.close()
    assert test_file.is_file(), "PNG file not created!"


def test_save_pdf(tmpdir: str) -> None:
    """Save a PDF figure."""
    test_file = Path(tmpdir) / "test_save.pdf"
    fig = FFig(show=SHOW)
    fig.plot()
    fig.save(test_file)
    fig.close()
    assert test_file.is_file(), "PDF file not created!"


def test_save_no_suffix(tmpdir: str) -> None:
    """Save a figure without suffix."""
    test_file = Path(tmpdir) / "test_save"
    if test_file.is_file():
        test_file.unlink()
    fig = FFig(show=SHOW)
    fig.plot()

    # with pytest.warns(UserWarning):
    fig.save(test_file)

    fig.close()
    assert test_file.with_suffix(".png").is_file(), "PNG file not created!"


def test_save_multi(tmpdir: str) -> None:
    """Save multiple figures at once."""
    test_file = Path(tmpdir) / "test_save.pdf"

    fig = FFig(show=SHOW)
    fig.plot()
    fig.save(test_file, ".png", "jpg")
    fig.close()
    assert test_file.is_file(), "PDF file not created!"
    assert test_file.with_suffix(".png").is_file(), "PNG file not created!"
    assert test_file.with_suffix(".jpg").is_file(), "JPG file not created!"


def test_save_nested_dir(tmp_path: Path) -> None:
    """Test save creating nested directories."""
    nested_dir = tmp_path / "a" / "b" / "c"
    filename = nested_dir / "plot.png"

    with FFig(show=SHOW) as fig:
        fig.plot([1, 2, 3])
        saved_paths = fig.save(filename)
        assert filename.exists()
        assert Path(saved_paths[0]).exists()


def test_save_no_suffix_logging(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Test save with a filename that has no suffix and check warning."""
    filename = tmp_path / "plot_no_suffix"
    with FFig(show=SHOW) as fig:
        fig.plot([1, 2, 3])
        with caplog.at_level(logging.WARNING):
            fig.save(filename)
            assert "has no suffix, defaulting to .png!" in caplog.text
            assert (tmp_path / "plot_no_suffix.png").exists()


@pytest.mark.parametrize("formats", [("pdf", "svg"), ("svg", "pdf")])
def test_save_returns_paths_in_requested_order(formats: tuple[str, str], tmp_path: Path) -> None:
    """The filename format comes first, followed by unique requested formats."""
    filename = tmp_path / "ordered.png"
    with FFig(show=False) as fig:
        fig.plot([1, 2, 3])

        paths = fig.save(filename, *formats, ".png", formats[0], dpi=40)

        assert paths == [filename, *(filename.with_suffix(f".{fmt}") for fmt in formats)]
        assert all(path.is_file() for path in paths)


@pytest.mark.parametrize("write_file", [True, False])
def test_save_draws_owned_figure_without_drawing_active_figure(
    tmp_path: Path, *, write_file: bool
) -> None:
    """Saving or refreshing a figure does not redraw another active figure."""
    with FFig(show=False) as saved, FFig(show=False) as active:
        saved.plot([1, 2, 3])
        active.plot([3, 2, 1])
        drawn = []
        saved.handle_fig.canvas.mpl_connect("draw_event", lambda _: drawn.append("saved"))
        active.handle_fig.canvas.mpl_connect("draw_event", lambda _: drawn.append("active"))

        paths = saved.save(tmp_path / "owned.png" if write_file else None, dpi=40)

        assert "saved" in drawn
        assert "active" not in drawn
        assert plt.gcf() is active.handle_fig
        assert paths == ([tmp_path / "owned.png"] if write_file else [])


@pytest.mark.parametrize("write_file", [True, False])
@pytest.mark.parametrize("figure_default", [True, False])
def test_save_display_override_is_local(
    tmp_path: Path, *, figure_default: bool, write_file: bool
) -> None:
    """A save override wins for that call; omission and None inherit the figure default."""
    filename = tmp_path / "display.png" if write_file else None
    figure = FFig() if figure_default else FFig(show=False)

    with figure, patch("matplotlib.pyplot.show") as display:
        for options, expected in (
            ({}, figure_default),
            ({"show": not figure_default}, not figure_default),
            ({"show": None}, figure_default),
            ({"show": not figure_default}, not figure_default),
            ({}, figure_default),
        ):
            display.reset_mock()
            paths = figure.save(filename, **options, dpi=40)
            assert display.call_args_list == ([call(block=False)] if expected else [])
            assert paths == ([filename] if filename is not None else [])


@pytest.mark.parametrize("value", [0, "yes"])
def test_save_rejects_invalid_show_before_layout_or_export(
    tmp_path: Path, value: int | str
) -> None:
    """Reject invalid display values before changing figure state or writing files."""
    filename = tmp_path / "invalid.png"
    with (
        FFig() as fig,
        patch.object(class_ffig.FFig, "set_parameters") as layout,
        patch("matplotlib.pyplot.show") as display,
    ):
        with pytest.raises(TypeError, match=r"\bshow\b"):
            fig.save(filename, show=value)

        layout.assert_not_called()
        display.assert_not_called()
        assert not filename.exists()


@pytest.mark.parametrize("failure_stage", ["directory", "file"])
def test_save_propagates_filesystem_failures(failure_stage: str, tmp_path: Path) -> None:
    """Neither creating the parent nor writing the output can silently fail."""
    failure_path = tmp_path / ("blocked" if failure_stage == "directory" else "plot.png")
    if failure_stage == "directory":
        failure_path.write_text("file, not directory", encoding="utf-8")
        filename = failure_path / "plot.png"
    else:
        failure_path.mkdir()
        filename = failure_path

    with FFig(show=False) as fig, pytest.raises(OSError, match=re.escape(str(failure_path))):
        fig.save(filename, dpi=40)


def test_save_stops_on_first_failed_format_without_hiding_previous_output(tmp_path: Path) -> None:
    """A failure raises; earlier files remain and later formats are not attempted."""
    filename = tmp_path / "partial.png"
    with FFig() as fig, patch("matplotlib.pyplot.show") as display:
        fig.plot([1, 2, 3])

        with pytest.raises(ValueError, match="not supported"):
            fig.save(filename, "unsupported", "svg", dpi=40)

        display.assert_not_called()

    assert filename.is_file()
    assert not filename.with_suffix(".svg").exists()
