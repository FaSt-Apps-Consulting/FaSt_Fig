# Copyright (c) 2026 Fabian Stutzki
"""Exercise constructor configuration and registration through the public API."""

from importlib import import_module
from pathlib import Path

import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

import fast_fig
from fast_fig import FFig, FigPresets


@pytest.mark.parametrize("module_name", ["fast_fig.fig_presets", "fast_fig.presets"])
def test_public_preset_modules_load_configuration_for_figures(
    module_name: str, tmp_path: Path
) -> None:
    """Both public module paths produce configuration accepted by FFig."""
    module = import_module(module_name)
    path = tmp_path / "presets.json"
    module.generate_file(path)

    presets = module.FigPresets.from_json(path)

    with FFig("s", presets=presets, show=False) as fig:
        assert fig.handle_fig.get_figwidth() == pytest.approx(10 / 2.54)


@pytest.mark.parametrize(
    ("options", "error", "field"),
    [
        ({"presets": {}}, TypeError, "FigPresets"),
        ({"presets": "preset.json"}, TypeError, "FigPresets.from_json"),
        ({"presets": Path("preset.yaml")}, TypeError, "FigPresets.from_yaml"),
        ({"template": "missing"}, ValueError, "missing.*available"),
        ({"template": 42}, TypeError, "template"),
        ({"heigth": 10}, TypeError, "heigth"),
        ({"width": -2}, ValueError, "width"),
        ({"height": float("inf")}, ValueError, "height"),
        ({"width": "10"}, TypeError, "width"),
        ({"fontsize": 0}, ValueError, "fontsize"),
        ({"linewidth": -1}, ValueError, "linewidth"),
        ({"fontfamily": [" "]}, ValueError, "fontfamily"),
        ({"nrows": 0}, ValueError, "nrows"),
        ({"ncols": 1.5}, TypeError, "ncols"),
        ({"isubplot": 0.5}, TypeError, "isubplot"),
        ({"sharex": "invalid"}, ValueError, "sharex"),
        ({"sharey": 1}, TypeError, "sharey"),
        ({"wspace": "wide"}, TypeError, "wspace"),
        ({"hspace": float("nan")}, ValueError, "hspace"),
        ({"title": []}, TypeError, "title"),
        ({"show": "yes"}, TypeError, "show"),
    ],
)
def test_invalid_constructor_options_fail_before_allocating(
    options: dict[str, str | float | Path | list[str] | dict[str, str]],
    error: type[Exception],
    field: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Invalid dynamic inputs never reach pyplot allocation."""

    def unexpected_allocation() -> Figure:
        pytest.fail("Invalid constructor input reached pyplot.figure")

    monkeypatch.setattr(plt, "figure", unexpected_allocation)
    with pytest.raises(error, match=field):
        vars(fast_fig)["FFig"](**options)


def test_constructor_failure_deregisters_only_its_own_figure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A native failure after allocation leaves existing figures registered."""

    def fail_native_setup(figure: Figure, **_options: int | bool | str) -> None:
        assert plt.fignum_exists(figure.number)
        pytest.fail("native subplot setup failed")

    with FFig(show=False) as existing:
        before = plt.get_fignums()
        monkeypatch.setattr(Figure, "subplots", fail_native_setup)
        try:
            with pytest.raises(pytest.fail.Exception, match="native subplot setup failed"):
                FFig(show=False)
            assert plt.get_fignums() == before
            assert plt.fignum_exists(existing.handle_fig.number)
        finally:
            for number in set(plt.get_fignums()) - set(before):
                plt.close(number)


def test_source_configuration_cannot_be_replaced() -> None:
    """The figure's source configuration has no writable public property."""
    attribute = "presets"
    with FFig(show=False) as fig, pytest.raises(AttributeError):
        setattr(fig, attribute, FigPresets())
