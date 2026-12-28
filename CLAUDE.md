# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

AGENTS.md (imported above) covers tooling, CI, packaging, and the release process. Keep those topics there; this file adds test shortcuts and architecture.

## Running a subset of tests

```bash
# Through the shared gate (sync + ty + pytest); extra arguments go to pytest
bash scripts/check.sh locked tests/test_colors.py

# Directly, for quick iteration
MPLBACKEND=Agg uv run --no-sync pytest tests/test_references.py::test_subplot2 --no-cov
uv run --no-sync ty check fast_fig
uv run --no-sync ruff check --fix . && uv run --no-sync ruff format .
```

`check.sh minimum` and `check.sh latest` rewrite `uv.lock` and re-sync the environment; do not run them in the working checkout.

## Architecture

`FFig` (`fast_fig/class_ffig.py`) is the public facade. It owns one figure (registered with pyplot unless created with `show=False` and not yet displayed) and coordinates the private `_*.py` modules that hold the logic: `_grid.py` (subplots), `_colors.py`/`_datasets.py` (cycles and tracking), `_export.py`, `_display.py`, `_limits.py`, `_legends.py`. Prefer extending those over adding logic or mixins to `FFig`.

**Three routes to Matplotlib.** Behavior depends on how a call reaches it:

1. Methods defined on `FFig` (`plot`, `pcolor`, `legend`, ...). Artist-creating ones use `@with_style`, and plotting ones also go through `ColorManager.track_plot`.
2. Anything else falls to `FFig.__getattr__`, which looks at `ax` first, then `figure`. Only names in the allowlists get wrapped: `AXES_PLOT_METHODS` (`_colors.py`) adds dataset tracking and styling; `AXES_STYLE_METHODS` / `FIGURE_STYLE_METHODS` (`_style.py`) add styling only. A test in `tests/test_delegation.py` fails when Matplotlib adds a drawing method that is in neither list.
3. Raw handles (`fig.ax.plot(...)`) deliberately bypass both.

**Styling is figure-local.** Each `FFig` holds its font, line, and colormap defaults in `self._style` and applies them with `mpl.rc_context` per call. Never write to global `rcParams`; other figures must be unaffected.

**Color and dataset tracking.** `ColorManager` (`_colors.py`) owns the mutable palette, the configured cycle, and a per-axis `DatasetHistory` (`_datasets.py`). The history identifies *primary* artists in a plotting call's return value (not caps, baselines, etc.) and holds them weakly; `last_color` and `colorbar()` inference resolve against artists still attached to the selected subplot. `_artist_colors.py` reads colors, and `_mappables.py` handles colorbar sources, including contour sets before Matplotlib 3.8.

**Grid replacement is transactional.** `SubplotGrid` (`_grid.py`) owns axes, selection, sharing, spacing, and automatic colorbars. `subplot()` and `clear()` replace the grid inside `FFig._replacing_grid()`: new axes are staged before the old ones are cleared, so a failure leaves the figure intact, and only then are histories, cycles, and the title reset. New per-axis state must be reset there and in `cla()`.

**Attributes are explicit.** `FFig.__setattr__` rejects public names that are not settable properties, so new public state needs a property. Removed names go into `_migration.py`, which produces the error naming the replacement.

**Presets are immutable and explicit.** `fig_presets.py` holds the built-ins, `FigPresets`, and the file loaders; `_preset_model.py` does validation and inheritance, and constructor overrides reuse its `resolve_template`. Precedence: built-ins, then `FigPresets`, then constructor kwargs. Files are never discovered from the working directory.

**Validate before mutating.** Invalid input raises `TypeError` or `ValueError` before any figure state changes; do not log and continue. Constructor and grid options are typed and checked in `_options.py`, so a new constructor kwarg must be added to its `TypedDict`s.

**Input conventions.** `_plot_input.py` normalizes `plot`/`semilogx`/`semilogy`/`loglog` input, and `step` with a single dataset: in a 2D array the first column is x and the rest are datasets (no orientation guessing), and DataFrames use their index as x. `width`/`height` are in cm.

## Conventions

- Private Matplotlib state and version-specific behavior must work from Matplotlib 3.7.3 up to the latest release.
- The README documents behavior contracts and a migration table in detail; update it along with public behavior changes.
- Ruff runs with `select = ["ALL"]`: files need a copyright header, and functions need docstrings and annotations.
- Public typing is tested: `tests/test_typing.py` runs `scripts/check_consumer_typing.py`, which checks the accepted and rejected usage in `scripts/typing_cases/`.
- In tests, construct figures with `show=False`, preferably as a context manager.
