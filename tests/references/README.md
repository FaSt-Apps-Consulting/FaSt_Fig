# PNG reference baselines

These six PNGs are the uncropped output of `FFig.save()` at 300 DPI. The
tests run with headless Agg and `matplotlib.rcdefaults()` scoped to each test;
FFig still supplies the preset sizes, font families, font sizes, and line widths.
The files were generated on arm64 macOS with Python 3.12.16, Matplotlib 3.11.2,
FreeType 2.14.3, NumPy 2.5.3, and Pillow 12.3.0. Stock settings resolve the sans
and serif presets to bundled DejaVu Sans and DejaVu Serif, use DejaVu Sans
mathtext, leave TeX off, and use `text.hinting=default` and `savefig.bbox=None`.

| PNG (without `test_`) | Historical Matplotlib | Preset (cm) | Original PNG (px) | Retained Agg PNG (px) |
| --- | --- | --- | --- | --- |
| `legend.png` | 3.9.4 | `ol`, 8 × 6 | 942 × 708 | 944 × 708 |
| `pcolor.png` | 3.7.2 | `m`, 15 × 10 | 1770 × 1179 | 1771 × 1181 |
| `pcolor_log.png` | 3.8.0 | `m`, 15 × 10 | 1770 × 1179 | 1771 × 1181 |
| `subplot2.png` | 3.9.4 | `m`, 15 × 10 | 1770 × 1179 | 1771 × 1181 |
| `subplot2x2.png` | 3.8.3 | `l`, 20 × 15 | 2361 × 1770 | 2362 × 1771 |
| `subplot6.png` | 3.9.4 | `l`, 20 × 15 | 2361 × 1770 | 2362 × 1771 |

The original PNGs identify Matplotlib but do not record the backend or full
runtime configuration. A controlled recreation matched all six pixel-for-pixel:
use each embedded Matplotlib version (FreeType 2.6.1), NumPy 1.26.4, stock rc
settings (`text.hinting=force_autohint`, factor 8), and the `MacOSX` backend.
Use the original source and tests from `ef6596f` for both pcolor cases and
`subplot2x2`, and from `4aac0ec` for the other three.

On that backend, FFig's `set_size_inches()` forwarded the size to the GUI.
The measured resize callbacks returned **314 × 236**, **590 × 393**, and
**787 × 590** integer logical pixels, respectively, at 100 logical DPI
(200 canvas DPI, device pixel ratio 2). The callbacks wrote these rounded
sizes back to the figure as inches; the 300-DPI export then tripled those
pixel dimensions. Changing only the backend to Agg with the historical
source and versions produced the retained dimensions. Agg keeps the
unrounded `cm / 2.54` dimensions until rasterization. The DPI metadata was
299.9994 for both sets. All six replacements capture that headless export,
not a new preset size or an intentional plot-style change.

The side-by-side review also shows denser automatic ticks in the Agg
subplots. The historical backend switch reproduced that difference too:
for example, `subplot2`'s y-axis tick intervals went from 2 to 1 on both
axes in Matplotlib 3.9.4. With the same `05cee8a` code and Agg backend,
Matplotlib 3.9.4 and 3.11.2 selected the same major tick locations in
all six cases.

On Agg 3.11.2, the tracked `05cee8a` package/tests and the revised package/tests
rendered identical pixels in every case under the same configuration.
Substituting NumPy 1.26.4, keeping an already-clean rc configuration instead
of resetting it, or forcing just the font/mathtext/TeX settings did not
change the pixels. Forcing `text.hinting=none` did reproduce the previous
candidate PNGs exactly, but changed all six renders (12.2–25.7 RGB RMS versus
stock settings) without changing any dimensions. That override and its
candidate PNGs were discarded. No claim is made about the original machine's
exact installed versions beyond the embedded Matplotlib metadata and the
pixel-exact recreation above.

Run `CI=true MPLBACKEND=Agg uv run --locked pytest tests/test_references.py`.
The comparison requires matching dimensions and keeps the 1.0 RMS threshold.
As a negative control, suppressing the white contour without changing the
export dimensions made `test_pcolor` fail with RMS 10.12.
