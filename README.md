# FaSt_Fig
FaSt_Fig is a wrapper for matplotlib that provides a simple interface for fast and easy plotting.

Key features:
- Predefined templates for consistent styling
- Figure instantiation in a class object
- Simplified plotting methods with smart defaults
- Automatic handling of DataFrames
- Context manager support for clean resource management
- Type hints and clear errors for better development experience

## Installation

```bash
pip install fast_fig
```

## Basic Usage

```python
from fast_fig import FFig

x = [1, 2, 3, 4, 5]
y1 = [2, 4, 5, 6, 10]
y2 = [1, 3, 2, 6, 9]

# Simple plot example
fig = FFig()
fig.plot(x, y1)
fig.show()

# Use large template and save figure to multiple formats
fig = FFig("l")
fig.plot(x, y1)
fig.save("plot.png", "pdf")
```

## Saving and exporting

`save("plot.png", "pdf", ".svg")` writes PNG, PDF, and SVG, returning
`[Path("plot.png"), Path("plot.pdf"), Path("plot.svg")]` in that order.
The filename's suffix comes first, followed by additional suffixes in request
order. Repeated suffixes are written once; `"pdf"` and `".pdf"` are equivalent.
Missing parent directories are created. A filename without a supported
suffix keeps its whole name, gains `.png`, and logs a warning: `save("run_0.5")`
writes `run_0.5.png`.

Resolution defaults to **300 dpi**. Override it with `dpi=600` or a positional
integer: `save("plot.png", 600, "pdf")`. When positional integers are supplied,
the last one takes precedence over the keyword DPI. Other save options, such as
`transparent=True` and `bbox_inches="tight"`, pass through to Matplotlib.
An explicit `format=` also retains native semantics: it overrides the encoding
for every output without changing the returned filenames.

Saving applies the layout, writes this figure, and draws its own
canvas. Another figure being active in pyplot does not redirect drawing.
`save(None)` applies the same layout and redraws without writing files,
returning `[]`. The figure's `show` setting still controls display afterward.

`save()` displays the figure without stopping your script. Configure this per
figure, or override it for one call:

| Setting | Effect |
| --- | --- |
| `FFig()` | `save()` displays and returns immediately |
| `FFig(show=False)` | The figure stays hidden and `save()` only saves; `block` has no effect as a default |
| `FFig(block=True)` | `save()` and `show()` wait until all windows are closed |
| `save(..., show=..., block=...)` | overrides both for this call |

`fig.show()` and `save(..., show=True)` always override `FFig(show=False)`.
Until then, a hidden figure is unknown to pyplot: notebooks, `plt.show()`, and
other figures do not display it, and `plt.gcf()` or `plt.close("all")` do not
affect it. Once displayed, it behaves like any other figure.

Without blocking, windows close when a plain script ends or a `with` block
exits. Set `block=True`, or end the script with `fig.show(block=True)`, to keep
them open. Displaying opens only this figure's window; notebooks and other
backends without windows display all open figures and ignore `block`.

Export failures raise their original exceptions immediately, including filesystem
errors and unsupported-format errors. No partial success list is returned.
Earlier files remain on disk if a later export fails; later formats are not
attempted. Failed or incomplete files are not automatically removed.

`save()` and `show()` call `set_parameters()`, which applies a tight layout and
then any configured `wspace` and `hspace`. Call it yourself to update the layout
without saving or displaying.

## Watermarks

`watermark()` places an image on the figure, offset by integer pixels. Add it
before saving; a missing file raises `FileNotFoundError`:

```python
fig.watermark("logo.png", xpos=100, ypos=100, alpha=0.15)  # the default values
```

## Titles

`FFig(title="Overview")` titles the axis of a single-plot figure, or the whole
figure when it has several subplots. A later `set_title()` or `suptitle()`
replaces it. Assigning `fig.title` changes it; clearing the figure restores it.

## Array Input

`plot(y)` plots a vector against generated x coordinates. Single-row and
single-column arrays are treated as vectors too.

For a 2D array, **the first column contains x coordinates and each remaining
column contains a dataset**, regardless of the number of rows or columns:

```python
with FFig() as fig:
    fig.plot([[0, 10, 100], [1, 20, 200], [2, 30, 300]])  # Two datasets
    fig.show()
```

Transpose row-oriented arrays explicitly with `data.T`. Automatic orientation
guessing is no longer used. Explicit `plot(x, y)` calls retain Matplotlib's
coordinate semantics; DataFrames continue to use their index as x.
The same input rules apply to `semilogx()`, `semilogy()`, and `loglog()`, and to
`step()` when it receives a single dataset.

## Context Manager

FaSt_Fig can be used as a context manager for automatic resource cleanup:

```python
with FFig("l", nrows=2, sharex=True) as fig:  # Large template, 2 rows sharing x-axis
    fig.plot([1, 2, 2.5], label="First")  # Plot in first axis/subplot
    fig.set_title("First plot")
    fig.next_axis()  # Switch to second axis/subplot
    fig.plot([0, 1, 2], [0, 1, 4], label="Second")  # Plot with x,y data
    fig.legend()  # Add legend
    fig.grid()  # Add grid
    fig.set_xlabel("X values")  # Label x-axis
    fig.save("plot.png", "pdf")  # Save as PNG and PDF
    # Figure automatically closed when exiting the with block
```

## Selecting a Subplot

Use `set_current_axis(index)` to select an existing subplot for subsequent
plotting, labels, legends, and limits. Indices start at zero and run across each
row. For two rows and three columns, they are:

```text
0  1  2
3  4  5
```

```python
with FFig(nrows=2, ncols=3) as fig:
    fig.set_current_axis(3)  # Fourth subplot: bottom-left
    fig.plot([1, 2, 3], [4, 5, 6])
    fig.set_title("Fourth plot")
    fig.save("subplots.png")
```

Selection preserves the grid and existing plots. Use `fig.next_axis()` to
advance; it wraps from the last subplot to the first. Calling
`fig.set_current_axis()` without an index also advances. Explicit indices wrap
too: `-1` selects the last subplot.

`fig.axes` holds all subplots in the same order, so `fig.axes[3]` is the subplot
selected by `set_current_axis(3)`. To draw on other axes of the figure, assign
them: `fig.ax = fig.twinx()`.

`fig.subplot(2, 3)` or `fig.subplot(nrows=2, ncols=3)` creates a new grid and
clears existing plots. It never selects a subplot.

## Plot Types

FaSt_Fig supports all plots of matplotlib.
The following plots have adjusted settings to improve their use.

```python
# Bar plots
fig.bar(x, height)

# Logarithmic scales
fig.semilogx(x, y)  # logarithmic x-axis
fig.semilogy(x, y)  # logarithmic y-axis

# 2D plots
x, y = np.meshgrid(np.linspace(-2, 2, 100), np.linspace(-2, 2, 100))
z = np.exp(-(x**2 + y**2))

fig.pcolor(z)  # pseudocolor plot
fig.colorbar(label="Values")  # add colorbar


fig.pcolor_log(z)  # pseudocolor with logarithmic color scale

fig.pcolor_square(z)  # pseudocolor with equal aspect ratio and hidden axes

fig.contour(z, levels=[0.2, 0.5, 0.8])  # contour plot

# Scatter plots
fig.scatter(x, y, c=colors, s=sizes)  # scatter plot with colors and sizes
```

`fill_between()` shades an area in the color of the last plot, or in the next
cycle color on an empty subplot. It defaults to `alpha=0.1` and no outline;
pass `color=`, `alpha=`, or `linewidth=` to change this:

```python
x = np.linspace(0, 10, 100)
y = np.sin(x)
fig.plot(x, y)
fig.fill_between(x, y - 0.1, y + 0.1)  # translucent band around the line
```

`fig.last_color` returns the color of the last remaining **primary dataset on
the selected subplot**. Selecting another subplot selects its own history.
An empty or cleared subplot raises `ValueError`, even when other subplots have data.

It works with lines, scatter, bars, histograms, fills, contours, meshes, images,
and delegated plotting methods. For multicolored datasets it returns the final
color entry; for images it returns the final pixel's mapped color. A call that
creates several datasets uses the last one. Colors are available before drawing.

Primary artists determine the color: bar/histogram patches, errorbar data lines,
stem markers, box bodies, violin bodies, and streamlines. Error-bar caps,
baselines, and summary overlays do not replace it. If an errorbar plot explicitly
omits its data line, its error bars represent the dataset. Stems without markers
use their stem lines.

Removed or moved artists no longer supply color to their original subplot;
lookup falls back to the preceding remaining primary artist. Labels, legends,
and grids do not select a different dataset. Line colors retain their native
Matplotlib specification; other plot types return RGBA.
Mutable color values are independent copies, so editing them cannot change the plot.

Image lookup maps only the final pixel with the image's normalization bounds,
computing bounds from the complete image when necessary. It includes source
pixel/colormap opacity multiplied by image opacity, and does not allocate or retain
a whole-image RGBA conversion.

```python
fig.bar([1, 2], [3, 4], color=["blue", "red"])
color = fig.last_color  # RGBA color of the final, red bar
```

### Palettes and color cycles

An internal `ColorManager` owns each figure's palette, cycle configuration, and
subplot-local dataset history. The public API remains on `FFig`.

`fig.colors` is a mutable mapping of names to normalized RGB/RGBA arrays.
Presets and palette assignments accept Matplotlib color strings and numeric
RGB/RGBA values. RGB components above `1` are interpreted on the `0-255` scale;
alpha is normalized separately, so `[255, 0, 0, 0.5]` keeps its `0.5` opacity.
Malformed, nonfinite, negative, or out-of-range palette entries raise `ValueError`
identifying the entry.

```python
fig.colors = {"accent": [255, 128, 0], "secondary": "#336699"}
fig.set_cycle(fig.colors, ["accent", "secondary"], ["-", "--"])
fig.plot(x, y)
next_color = fig.get_next_color()
```

Replacing or editing `fig.colors` does not change the active cycle until
`set_cycle()` is called. That call validates the palette and cycle, resets all
managed axes in this figure, and applies the configuration to future subplot
grids. It visits every color for one linestyle before moving to the next style.
It does not change global color-cycle defaults or other figures.

Unknown names in a cycle, an empty sequence, invalid colors, and invalid
linestyles raise `ValueError` before changing the active configuration.

Matplotlib maintains independent cycle positions for each axis and separate
line and fill/scatter cycles. `get_next_color()` advances only the current
axis's line cycle; it does not change `last_color`. Clearing an axis restarts
the configured cycle, while merely selecting another subplot preserves its
position. Clearing the figure recreates its configured subplot grid and keeps
the selected subplot available for drawing.

### Clearing and reusing figures

- `clear()` rebuilds the whole subplot grid and returns `None` on success.
- `clf(keep_observers=False)` uses the same figure reset and returns `None`.
- `cla()` clears only the selected subplot and returns `None`.

Whole-figure clearing preserves the grid configuration, selected subplot,
sharing, spacing, styles, and configured cycles. Axis clearing leaves other
subplots and their cycle positions intact. Both discard handles to cleared
line, bar, and surface data; replacing the subplot grid also discards old handles.
Axis clearing also removes colorbar axes automatically created for its data.
Explicitly supplied `cax` axes remain caller-managed.

`colorbar()` infers the latest live surface on the selected subplot. You can
also pass a surface explicitly with the keyword-only `mappable=` argument.
Missing, removed, cleared, or wrong-subplot surfaces raise `ValueError`.
Positional `cax` remains supported:

```python
surface = fig.pcolor(data)
fig.colorbar(mappable=surface, label="Values")
# Or use an explicit colorbar axes as the first positional argument:
fig.colorbar(cax, mappable=surface)
```

## Legends and axis limits

`legend()` uses Matplotlib's legend entries for the selected subplot.
`legend_entries()` returns their original handles and labels, and `legend_count()`
counts entries, so a bar or errorbar container counts once. `get_all_labels()`
collects the same eligible labels across the managed subplot grid in subplot
order. Empty and underscore-prefixed labels are omitted; duplicates are retained.

Use `legend(labels="Series")` to name one dataset, or supply a sequence to name
all supported datasets, including unlabeled ones. Names are assigned in native
legend order: individual artists in axes order, followed by containers.
This covers lines, scatter, fills, bars, errorbars, and stems. Artists labeled
`"_nolegend_"` are excluded, so container internals do not consume labels.
The number of names must match exactly; a mismatch raises `ValueError` before
changing any labels. The new names persist in the legend helpers. An empty
automatic legend removes any previous legend.

Explicit proxy handles and positional legend forms retain native semantics:
`legend(handles=[proxy], labels=["Reference"])` or `legend([proxy], ["Reference"])`.
These forms control the displayed legend without renaming the axes' datasets.

`set_xlim()` and `set_ylim()` with no bounds refresh live artist limits and fit
the selected dimension tightly, with zero margin. Lines, collections (including
scatter, fills, and meshes), patches (including bar widths and baselines), and
images contribute through Matplotlib's data-limit rules. Removed artists no longer
contribute; edited artists use their current data. Shared axes fit their combined
data, and inverted axes retain their direction.
Explicit refitting includes attached collections in data coordinates even if they
were originally added with `autolim=False`.

Automatic fitting enables autoscaling for that dimension, so later plotting can
expand it. Add padding afterward with `margins(x=0.05)` or `margins(y=0.1)`.
The other dimension keeps its limits and autoscale settings. Empty/nonfinite
data leave the view unchanged; constant data use Matplotlib's nonsingular
expansion. Logarithmic fitting uses positive data and native log-scale rules.

Explicit bounds remain fixed: `set_xlim(0, 10)` or `set_ylim([0, 20])`.
A single finite bound changes only that edge. The sentinel pair
`(np.inf, -np.inf)` requests automatic fitting; other nonfinite explicit bounds
leave their edges unchanged. Equal resulting bounds leave the view unchanged without
warnings. Invalid bound inputs raise `TypeError` or `ValueError` and preserve the
prior view.

## DataFrame Support

FaSt_Fig has built-in support for pandas DataFrames:

```python
import pandas as pd

# Create a DataFrame with datetime index
df = pd.DataFrame(
    {"A": [1, 2, 3, 4], "B": [2, 4, 6, 8]}, index=pd.date_range("2024-01-01", periods=4)
)

fig = FFig()
fig.plot(df)  # Automatic handling:
# - Each column becomes a line
# - Column names become labels
# - Index used as x-axis
# - Date index sets x-label to "Date"
```

## Matplotlib interaction

FaSt_Fig provides direct access to matplotlib objects through these handlers:

- `fig.ax`: Axes used by plotting calls
- `fig.axes`: Tuple of all subplots, in row-wise order for every grid shape
- `fig.figure`: Figure instance for figure-level operations
- `fig.lines`: Remaining lines of the latest line plot on `fig.ax`

`fig.nrows`, `fig.ncols`, and `fig.index` describe the grid. Except for `fig.ax`,
these attributes are read-only. Assigning an unknown attribute, such as
`fig.xlim = (0, 5)`, raises an `AttributeError`; use `fig.set_xlim(0, 5)`.

```python
fig.ax.set_yscale("log")  # Direct matplotlib axis methods
fig.figure.tight_layout()  # Adjust layout
fig.lines[0].set_linewidth(2)  # Modify line properties
fig.axes[0].set_title("First subplot")  # Access any subplot
```

These handles provide full access to matplotlib's functionality when needed.

FFig's own and delegated plotting methods call the original axes methods and
record primary artists from their returned results. Numeric-only spectral
results use the newly added data line. Tracking is limited to recognized plotting
and data-artist insertion methods. FFig owns `clear()`, `clf()`, and `cla()` so
clearing also updates its stored state and configured cycles.

Plotting and selected text/axes-creation calls also run with this figure's
font and line defaults. These scoped calls preserve native arguments, results,
and metadata; `__wrapped__` exposes the underlying method. For example,
`set_title()`, `text()`, and `twinx()` use the figure's defaults without resetting
its color cycles. Getters and ordinary setters retain their native bound methods.

Direct calls through `fig.ax` and other raw Matplotlib handles remain
available but bypass automatic style scoping and color tracking. Custom plotting
extensions also bypass these automatic features.

`fig.set_cycle(...)` remains the public entry point; `ColorManager` owns its
validation and cycle configuration.

## Presets

`FigPresets` is the immutable source configuration for newly created figures.
The built-in templates are `m` (15x10 cm), `s` (10x8 cm), `l` (20x15 cm),
`ol` (8x6 cm), `oe` (12x8 cm), and `square` (10x10 cm). Each defines
`width`, `height`, `fontfamily`, `fontsize`, and `linewidth`.

Pass an instance through `FFig(..., presets=...)`, or load a file explicitly:

```python
from fast_fig import FFig, FigPresets

defaults = FigPresets()
custom = FigPresets({"s": {"fontsize": 10}})
json_presets = FigPresets.from_json("my_presets.json")
yaml_presets = FigPresets.from_yaml("my_presets.yaml")

with FFig("s", presets=json_presets, width=12) as fig:
    fig.plot([1, 2, 3])
    fig.save("plot.png", show=False)
    source_configuration = fig.presets
```

The constructor accepts a mapping of overrides and copies, resolves, and
validates it immediately. `from_json(path)` and `from_yaml(path)` accept a
string or `Path` and return a new `FigPresets`. No working-directory discovery
or fallback file loading occurs; choose and load configuration explicitly.

JSON and YAML retain the root shape: named template entries (`"m"`, `"s"`,
and custom names) sit alongside `"colors"`, `"color_seq"`, `"linestyle_seq"`,
and `"colormap"`; there is no `"templates"` wrapper. This complete JSON
example defines a valid custom palette and matching color cycle:

```json
{
  "s": {"fontsize": 10},
  "paper": {"width": 8, "height": 6, "fontfamily": "serif"},
  "colors": {
    "ink": [20, 40, 80],
    "accent": "#c05030"
  },
  "color_seq": ["ink", "accent"],
  "linestyle_seq": ["-", "--"],
  "colormap": "viridis"
}
```

Overriding a built-in template merges supplied fields into that template;
unspecified small-template dimensions remain 10x8 cm. A custom template starts
with the original built-in medium values, then applies its fields. Palette,
`color_seq`, and `linestyle_seq` each replace their whole corresponding
section. The final palette and cycles are validated together, so every cycle
name must exist in the resulting palette and cycle sequences cannot be empty.
Invalid fields, colors, styles, or references raise errors during construction
or loading.

`"colormap"` names the default Matplotlib colormap for every color-mapped plot:
`pcolor`, `imshow`, `contour`, `contourf`, `scatter`, and others. The built-in
default is `nipy_spectral`. Override it for one figure with
`FFig(colormap="viridis")`, or for one call with `cmap=`.

Configuration precedence is built-in defaults, then explicit `FigPresets`,
then constructor overrides such as `width=12` or `fontsize=14`. `fig.presets`
is a read-only property exposing the source configuration through read-only
`templates`, `colors`, `color_seq`, `linestyle_seq`, and `colormap`. Template mappings,
palette values, and sequences are immutable. Constructor overrides and later
runtime styling do not change this source snapshot.

The canonical preset module is `fast_fig.fig_presets`. `FigPresets` and its
read-only template value type, `FigTemplate`, can also be imported directly
from `fast_fig`:

```python
from fast_fig import FigPresets, FigTemplate
from fast_fig.fig_presets import generate_file

template: FigTemplate = FigPresets().templates["s"]
generate_file("presets.json")
```

`generate_file()` writes explicit example JSON/YAML files from the built-in
defaults. It does not discover or load files.
The former `define_presets`, `fill_preset`, and `load_config` helpers and
mutable `DEFAULT_PRESETS` are removed. Use `FigPresets(mapping)`,
`FigPresets({"custom": partial}).templates["custom"]`, explicit
`FigPresets.from_json(...)` / `from_yaml(...)`, and a new `FigPresets()`
instance with its read-only properties, respectively.

Font and line defaults belong to each FFig. Creating another figure, selecting
subplots, or clearing and recreating axes does not replace them. Relevant FFig
calls temporarily apply these defaults and restore the surrounding Matplotlib
configuration afterward, including when a call raises an error. Explicit styling
arguments, such as `plot(..., linewidth=4)` or `set_title(..., fontsize=15)`, take
precedence over the template.

The built-in color sequence is blue, red, green, orange; the built-in
linestyles are solid (`-`), dashed (`--`), dotted (`:`), and dash-dot (`-.`).

## Breaking changes and migration

The following changes require updates when moving from the previous public API.
Invalid operations now raise `TypeError` or `ValueError` rather than logging,
silently selecting a default, or returning a failure boolean.

| Previous behavior or call | New behavior or migration |
| --- | --- |
| `FFig(presets="a.json")` or `FFig(presets=Path("a.yaml"))` | Load explicitly with `FFig(presets=FigPresets.from_json("a.json"))` or `FigPresets.from_yaml("a.yaml")`. |
| `FFig(presets={...})` | Wrap mappings with `FFig(presets=FigPresets({...}))`. |
| Working-directory preset discovery or fallback to a file | Construct `FigPresets()` or explicitly load a chosen JSON/YAML file. |
| Unknown template silently selects medium | Unknown requested names raise `ValueError`; choose a listed template. |
| Partial `{"s": {"fontsize": 10}}` inherits medium dimensions | Built-in template fields merge into that built-in template, retaining small dimensions. Custom templates inherit original medium values. |
| Mutate/replace `fig.presets`, or read `fig.presets["s"]` | Inspect `fig.presets.templates["s"]`; construct a new `FigPresets` and `FFig` to change source configuration. |
| Cycle names are skipped with warnings; invalid cycles/limits are logged | Invalid references and values raise `TypeError` or `ValueError`; correct the input and retry. |
| `clear()` or `close()` reports success with a boolean | Successful lifecycle calls return `None`; failures raise. |
| Reuse after `close()` is unsupported | `close()` deregisters the window from pyplot; the Python object remains usable for plotting, clearing, and export. |
| `fig.count(...)`, `fig.reshape(...)`, or other accidentally delegated container methods | Use explicit handles such as `fig.lines` or `fig.axes` and their documented Matplotlib APIs. |
| `fig.plot(data=values)` supplies the primary data argument | Pass primary data positionally (`fig.plot(values)`); `data=` is reserved for Matplotlib's named-data mapping. |
| `save()` blocks a script and displays every open figure | It displays only this figure and returns immediately. Use `FFig(block=True)` or `save(..., block=True)` to wait. |
| `FFig(show=False)` figures are available through `plt.gcf()` and `fig.figure.number` | They are unknown to pyplot until `fig.show()` or `save(..., show=True)`. Use `fig.figure` and `fig.close()`. |
| Reading or setting `fig.figure_show` | Pass `show=` to `FFig` or `save()`. |
| `imshow()`, `contour()`, `contourf()`, and mapped `scatter()` use `viridis` | Every plot uses the configured colormap, `nipy_spectral` by default. Use `FFig(colormap="viridis")` or a preset for the old look. |
| `loglog(matrix)` plots every column against the row index | The first column is x, as in `plot()`. |
| `handle_fig`, `current_axis`, `handle_plot` | `figure`, `ax`, `lines` |
| `handle_axis`, shaped by the grid | `axes`, always a flat tuple; `handle_axis[1, 0]` in a two-column grid is `axes[2]` |
| `subplot_nrows`, `subplot_ncols`, `subplot_index` | `nrows`, `ncols`, `index` |
| `subplot_sharex`, `subplot_sharey`, `subplot_wspace`, `subplot_hspace` | Pass `sharex=`, `sharey=`, `wspace=`, or `hspace=` to `FFig(...)` or `subplot(...)`. |
| Reading `fig.linewidth` | Pass `linewidth=` to `FFig(...)`; read a preset value from `fig.presets.templates[fig.template].linewidth`. |
| `fig.logger` | Use `logging.getLogger("fast_fig")`. |
| `handle_bar`, `handle_surface` | Keep the artist returned by the plotting method. |
| `bar_plot(...)` | `bar(...)` |
| `subplot(3)`, `subplot()` | `set_current_axis(3)`, `next_axis()` |
| Assigning unknown attributes on `FFig` is ignored | Raises `AttributeError`; call the matching `set_...()` method. |
| `fast_fig.presets` | `fast_fig.fig_presets`, or import `FigPresets` from `fast_fig`. |
| `define_presets(mapping)` | Use `FigPresets(mapping)` and its read-only inspection properties. |
| `fill_preset(partial)` | Use `FigPresets({"custom": partial}).templates["custom"]`. |
| `load_config(path)` | Use `FigPresets.from_json(path)` or `FigPresets.from_yaml(path)`. |
| Mutate/import `DEFAULT_PRESETS` | Construct `FigPresets()` and inspect its read-only properties. |

`generate_file(...)` remains an explicit writer of built-in JSON/YAML examples.
It neither discovers nor loads ambient configuration.

These compatible controls and correctness fixes do not require migration:

| Behavior | Current contract |
| --- | --- |
| Native log plotting | `semilogx()` and `semilogy()` apply scale options through Matplotlib's native scale methods. |
| Grid replacement | Invalid grid options raise before replacing the existing subplot grid. |
| Colorbar source | Inference uses the selected subplot's live mappable. Pass `mappable=surface` explicitly when needed; positional `cax` remains supported. |

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

### Release checks

GitHub, Woodpecker, and local development use the same verification commands:

```bash
bash scripts/check.sh lint
bash scripts/check.sh locked
```

Typing probes check both accepted inputs and a rejected argument; a missing or
failing checker fails the test. The wheel includes `py.typed` for installed type
discovery. Rendering tests run in CI with Agg and bundled DejaVu fonts. Their
reviewed PNGs require matching dimensions and allow only 1.0 RMS difference on
the 8-bit channel scale. Review images before updating a baseline.
The provenance and controlled backend experiments for every baseline are recorded
in `tests/references/README.md`. Historical MacOSX resize rounding explains the
small canvas-size differences from headless Agg; the fixtures retain stock text
hinting and font settings.

Both CI providers test locked dependencies on Python 3.12–3.14. GitHub tests
minimum direct dependencies on 3.12 and latest compatible dependencies on 3.14;
Woodpecker runs both dependency boundary profiles on 3.12. The tested floors are NumPy
1.26.0, Matplotlib 3.7.3, pandas 2.1.1, and PyYAML 6.0.2. Boundary jobs run native
behavior checks; rendering snapshots run with the locked renderer.
`scripts/check.sh minimum` and `scripts/check.sh latest` select those dependency
profiles. Run these in a fresh checkout: resolving a different profile updates
`uv.lock`. Each test profile runs the package type checker before pytest.

Testing does not build distributions. The release workflow calls the reusable
test workflow for the same commit, then builds once. A separate validation job
downloads that artifact and checks its installed wheel. Only after validation
do the deployment jobs download and publish the same artifact, without rebuilding.
Main pushes enter this orchestration directly, avoiding a duplicate test workflow;
pull requests run verification alone.

To build and validate locally, start with an empty `dist/`:

```bash
uv build
bash scripts/check-wheel.sh dist
```

Artifact validation requires exactly one wheel and one sdist, creates a temporary
environment, and leaves the distributions unchanged. The isolated interpreter
must load the installed wheel, not this checkout. The
smoke check verifies distribution metadata, its four runtime dependencies,
`py.typed`, plotting and colorbars, PNG/PDF/SVG exports, default 300 dpi sizing,
and figure cleanup. The verification and artifact checks are independent of the
provider's deployment mechanism; PyPI credentials and approval remain confined
to the publishing jobs.

## License

Licensed under MIT License. See [LICENSE](https://codeberg.org/FaSt-Apps/FaSt_Fig/src/branch/main/LICENSE) for details.

## Author

Written by Fabian Stutzki (fast@fast-apps.de)

For more information, visit [www.fast-apps.de](https://www.fast-apps.de)
