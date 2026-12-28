# Changelog of FaSt_Fig

## [0.9.0] - 2026-12-28

- Breaking: Rename `handle_fig`, `handle_axis`, `current_axis`, and `handle_plot` to `figure`, `axes`, `ax`, and `lines`, and `subplot_nrows`, `subplot_ncols`, and `subplot_index` to `nrows`, `ncols`, and `index`. `axes` is always a flat, row-wise tuple. Old names raise an error naming the replacement.
- Breaking: Remove `handle_bar`, `handle_surface`, `linewidth`, `logger`, and `bar_plot()`; use returned artists and `bar()`. `contour()` and `scatter()` are forwarded to Matplotlib with unchanged behavior.
- Breaking: `subplot()` only creates grids. Select with `set_current_axis()` or `next_axis()`.
- Breaking: Assigning unknown attributes raises `AttributeError` instead of having no effect.
- Breaking: Remove the `fast_fig.presets` module in favor of `fast_fig.fig_presets`.
- Interactive completion lists forwarded Matplotlib methods.
- Breaking: Every color-mapped plot now uses one default colormap, `nipy_spectral`, instead of `pcolor` differing from `imshow`, `contour`, and others. Configure it with the `colormap` preset entry or `FFig(colormap=...)`.
- Breaking: `loglog()` follows the array and DataFrame rules of `plot()`. `step()` does so for a single dataset, which previously raised an error.
- Own subplot axes, selection, spacing, and automatic colorbars in one `SubplotGrid`. The grid state on `FFig` is read-only; `ax` still accepts other axes of the same figure, such as a twin.
- Fix: `bar_label()`, `clabel()`, `quiverkey()`, and `pie_label()` use the figure's font settings.
- Fix: Copying an `FFig` no longer ends in a `RecursionError`.
- Fix: `save("run_0.5")` writes `run_0.5.png`; an unsupported ending is part of the name instead of a file format. A boolean passed as positional DPI raises `TypeError`.
- Fix: `set_title()` and `suptitle()` replace a title given to `FFig(title=...)` instead of being overwritten by `save()` and `show()`. `fig.title` can be reassigned.
- `fill_between()` uses the next cycle color on an empty subplot instead of raising an error.
- Organize presets in `fig_presets.py`, validated values in `_preset_model.py`, and shared palette/cycle rules in `_palette.py`. Expose the read-only `FigTemplate` type through the public API.
- Breaking: Replace raw mappings, paths, ambient preset discovery, mutable `DEFAULT_PRESETS`, and the `define_presets()`, `fill_preset()`, and `load_config()` helpers with explicit `FigPresets(...)`, `FigPresets.from_json()` / `.from_yaml()`, and read-only `fig.presets.templates`, `.colors`, `.color_seq`, and `.linestyle_seq`. `FFig(..., presets=...)` accepts only `FigPresets` or `None`; constructor style overrides take precedence over preset values.
- Breaking: Unknown template names and unsupported or invalid preset fields, color references, limits, and cycles raise errors instead of selecting defaults, being ignored, warned about, or logged. `clear()`, `clf()`, and `close()` return `None` on success; use `fig.lines` or `fig.axes` for container operations rather than forwarded list/array methods.
- Breaking: `fig.plot(data=...)` now uses Matplotlib's named-data mapping semantics; pass positional data to plot an array. Use `fig.colorbar(mappable=surface)` to specify a surface explicitly; positional `cax` remains supported.
- Breaking: `save()` still displays by default, but no longer blocks, and shows only its own window instead of every open figure. `FFig(block=True)` makes `save()` and `show()` wait; `save(..., show=..., block=...)` and `show(block=...)` override one call. `FFig(show=False)` disables display and any default blocking. `figure_show` is removed.
- Fix: `FFig(show=False)` figures no longer appear in notebooks or when another figure is displayed. They stay unknown to pyplot (`plt.gcf()`, `plt.close("all")`) until `show()` or `save(show=True)` displays them.
- Fix: Apply native logarithmic scale options in `semilogx()` and `semilogy()`, preserve existing plots when a replacement subplot grid is rejected, and infer colorbars from the selected subplot's live mappable.
- Preserve `fast_fig.fig_presets.generate_file()` as an explicit writer of built-in JSON/YAML examples; it does not discover configuration files.
- Document the existing `set_current_axis()` selector, including row-wise indexing, wrapping, and plot preservation; add direct plot-routing regression coverage.
- Align watermark position annotations and defaults with Matplotlib's integer pixel offset contract.
- Separate reusable source verification, one artifact build, downloaded-artifact validation, and deployment; share verification commands across CI providers.
- Explain each rendering baseline through controlled MacOSX/Agg comparisons and retain stock text hinting instead of forcing new font rasterization.
- Require locked package/API typing checks and CI rendering comparisons; ship `py.typed`, test minimum/latest dependencies, and smoke-test the built wheel before publishing.
- Align the Matplotlib and pandas dependency floors with Python 3.12 wheels (3.7.3 and 2.1.1 respectively).
- Draw the exported figure's own canvas, preserve requested output order while removing duplicate suffixes, and propagate export failures immediately instead of returning silent partial success.
- Relabel whole legend datasets across lines, scatter, and containers; count native entries consistently and collect subplot labels without annotation labels.
- Fit automatic limits to live lines, collections, patches, and images with zero margin, shared-axis data, preserved inversion, and configurable padding afterward.
- Isolate nested presets from defaults and caller configuration; reject explicit missing preset files and document configuration precedence and entry replacement.
- Make `last_color` subplot-local and dataset-based, ignoring caps, baselines, and summary decorations while handling artist removal/movement.
- Resolve only the final image pixel using full-dataset normalization bounds and image opacity; return independent color values without whole-image RGBA allocation or retention.
- Keep `clear()`, `clf()`, `cla()`, and subplot-grid replacement safe for reuse; discard cleared artist handles and reject colorbars for missing, detached, or foreign-subplot surfaces.
- Isolate each figure's font and line defaults instead of changing global Matplotlib settings. Plotting and selected text/axes-creation calls use scoped defaults, with explicit artist arguments taking precedence.
- Breaking: 2D array input to `plot()`, `semilogx()`, and `semilogy()` now uses the first column as x and the remaining columns as datasets. Transpose row-oriented data explicitly; orientation is no longer guessed from shape.
- Treat single-row and single-column arrays as vectors with generated x coordinates.
- Preserve Matplotlib coordinate semantics when explicit x/y arguments are supplied.

## [0.8.4] - 2026-09-20

- Add title argument to FFig, applied by save() and show()
- Add PyPI publish pipeline with trusted publishing
- Align packaging with the Python Packaging User Guide (explicit build-system, drop stdlib-shadowing dependencies, add project URLs and classifiers)
- Update GitHub Actions to Node 24 runtime

## [0.8.3] - 2026-09-14

- Improve typing for array-like arguments
- set_ylim and set_ylim with finite limits

## [0.8.2] - 2026-04-19

- Add __repr__ and __str__ methods
- Add get_all_labels
- Improve test coverage

## [0.8.0] - 2025-08-28

- Improve figure handling without number
- Plot with list/tuple of vectors

## [0.6.1] - 2025-06-06

- Show with default block=False

## [0.6] - 2025-01-26

- Automatically pass matplotlib methods by __getattr__

## [0.5.3] - 2024-07-04

- Finalize migration to pathlib
- Fix relative import

## [0.5.2] - 2024-06-23

- Implement pylint and ruff warnings
- Add type annotations
- Add logging

## [0.5.1] - 2024-03-28

- Rename class to FFig

## [0.5] - 2024-03-26

- FaSt_Fig initial release, based on classfig
