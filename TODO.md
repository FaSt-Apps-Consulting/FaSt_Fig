# FFig review follow-up

Completed: column-based array input (1), figure-local styling (2), lifecycle safety (3),
efficient color lookup (4), reliable presets (5), legends and limits (6),
subplot-local dataset colors (7), reliable exports (8), and release checks (9).

- [x] **Lifecycle (3):** Make `clear()`, `cla()`, and `clf()` leave usable axes; reset stale plot/surface handles and prevent colorbars using cleared data.
- [x] **Color lookup (4):** Resolve image colors without whole-image RGBA conversion; return small, independent color values.
- [x] **Presets (5):** Copy nested defaults, preserve caller-owned configuration, reject explicit missing files, and define configuration precedence.
- [x] **Legends and limits (6):** Handle lines, bars, scatter, and mixed plots consistently; fix labels/counts and define automatic limits and margins.
- [x] **Dataset colors (7):** Make `last_color` subplot-local and dataset-based; separate decorations, handle removal/movement/clearing, and define multicolor behavior.
- [x] **Exports (8):** Draw the saved figure, report failures consistently, and return output paths in deterministic order.
- [x] **Release checks (9):** Require reliable typing/rendering checks, test dependency boundaries, and smoke-test installation from the built wheel.

All review follow-ups are complete.
