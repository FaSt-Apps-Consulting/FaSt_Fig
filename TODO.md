# FFig review follow-up

Completed: column-based array input (1), figure-local styling (2), and lifecycle safety (3).

- [x] **Lifecycle (3):** Make `clear()`, `cla()`, and `clf()` leave usable axes; reset stale plot/surface handles and prevent colorbars using cleared data.
- [ ] **Color lookup (4):** Resolve image colors without whole-image RGBA conversion; return small, independent color values.
- [ ] **Presets (5):** Copy nested defaults, preserve caller-owned configuration, reject explicit missing files, and define configuration precedence.
- [ ] **Legends and limits (6):** Handle lines, bars, scatter, and mixed plots consistently; fix labels/counts and define automatic limits and margins.
- [ ] **Dataset colors (7):** Make `last_color` subplot-local and dataset-based; separate decorations, handle removal/movement/clearing, and define multicolor behavior.
- [ ] **Exports (8):** Draw the saved figure, report failures consistently, and return output paths in deterministic order.
- [ ] **Release checks (9):** Require reliable typing/rendering checks, test dependency boundaries, and smoke-test installation from the built wheel.

Proposed next step: color lookup and dataset tracking together.
Address the remaining proposals one by one.
