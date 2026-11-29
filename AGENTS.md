# AGENTS.md

Agent knowledge base for the FaSt_Fig repository.

## Project

FaSt_Fig is a matplotlib wrapper providing a simple interface for fast plotting:
FFig class with presets/templates, DataFrame handling, subplot management, and
automatic resource cleanup via context manager. Pure-source package (no C
extensions), single import package `fast_fig/`.

- **Requires Python**: `>=3.12` (CI tests 3.12–3.14)
- **Runtime deps**: numpy, matplotlib, pandas, pyyaml (only 4 — stdlib packages
  are never listed as dependencies)
- **Version single source**: `version` in `pyproject.toml` (no `__version__` in code)
- **License**: MIT (`license = "MIT"` SPDX expression, PEP 639)

## Tooling

The project uses **uv** as the package manager (uv.lock is committed).

```bash
uv sync --locked          # reproducible install (also updates via `uv lock`)
bash scripts/check.sh lint    # shared lint + formatting gate
bash scripts/check.sh locked  # required types + full pytest, including rendering
uv build                  # build sdist + wheel into dist/
bash scripts/check-wheel.sh dist  # validate existing artifacts without rebuilding
```

Rendering tests always run in CI using Agg and bundled DejaVu fonts. The six
reviewed PNG baselines use exact dimensions and a 1.0 RMS image-comparison
tolerance for minor antialiasing differences. Do not bypass the locked rendering
gate or regenerate baselines without inspecting the changes. Public API typing
probes require the locked `ty` dependency and fail if it cannot run.

## CI

- **GitHub Actions** (source of truth):
  - `.github/workflows/python-package.yml` — reusable verification plus PR trigger; locked tests on 3.12–3.14, minimum direct dependencies on 3.12, latest compatible dependencies on 3.14; no builds
  - `.github/workflows/publish-to-pypi.yml` — main/tag/manual orchestrator: same-commit verification, one artifact build/upload, separate downloaded-artifact validation, then infrastructure-specific publishing
- **Codeberg Woodpecker** (`.woodpecker/lint.yaml`, `.woodpecker/test.yaml`,
  `.woodpecker/dependencies.yaml`) — locked matrix plus minimum/latest boundary checks

Boundary jobs run native behavior tests; image baselines belong to the locked
renderer and run in every locked job. Tested direct dependency floors are NumPy
1.26.0, Matplotlib 3.7.3, pandas 2.1.1, and PyYAML 6.0.2. The Matplotlib/pandas
floors provide wheels for the minimum supported Python 3.12.
Both CI providers call `scripts/check.sh` with `lint`, `locked`, `minimum`, or
`latest`. Boundary profiles update the lockfile and belong in a fresh checkout.
Artifact validation calls `scripts/check-wheel.sh`, requires one wheel and one
sdist, and never rebuilds them. Do not copy test commands into publishing jobs.

## Release process (v0.8.x)

Releases are published automatically from GitHub Actions using **Trusted
Publishing (OIDC)** — no API tokens or secrets are used anywhere.

### One-time setup (already done)

- Trusted publishers registered on **pypi.org** (environment `pypi`) and
  **test.pypi.org** (environment `testpypi`, separate account). Both must use:
  owner `FaSt-Apps-Consulting`, repo `FaSt_Fig`, workflow **`publish-to-pypi.yml`**,
  matching environment name. Pending publishers become active after first use.
- GitHub Environments: `pypi` (required reviewers = manual approval gate) and
  `testpypi` (no approval).

### Steps

1. **Develop on `dev`**, then prepare the release in `dev`:
   - Bump `version` in `pyproject.toml` (e.g. `0.8.4`)
   - Add entry to `CHANGELOG.md` (`## [x.y.z] - YYYY-MM-DD` + bullet list)
   - `uv lock` to update uv.lock (it records the project's own version)
2. **Verify locally**:
   - `rm -rf dist/* && uv build` and inspect wheel metadata
   - `bash scripts/check.sh lint` and `bash scripts/check.sh locked`
   - `bash scripts/check-wheel.sh dist` to install and check the newly built wheel
3. **Merge `dev` → `main` and push** — the publish workflow runs its build job
   and the `publish-to-testpypi` job (TestPyPI dry run of the exact artifacts).
4. **Tag the release — the PyPI trigger**:
   ```bash
   git tag v0.8.4 && git push origin v0.8.4
   ```
   The tag **must** start with `v` (workflow trigger is `tags: ["v*"]`).
   Skipping the tag is why PyPI stays unpublished after a main push.
5. **Approve the PyPI deployment**: the `publish-to-pypi` job requires manual
   approval (required reviewers on the `pypi` environment). In Actions →
   "Publish Python distribution to PyPI and TestPyPI" → Review deployments →
   approve.
6. **Verify**: `https://pypi.org/p/fast_fig` shows the new version with sdist +
   wheel and PEP 740 attestations; the publisher flips from pending to active.

### Troubleshooting

- `invalid-publisher` / "no corresponding publisher" → the trusted-publisher
  registration does not match the OIDC claims. Compare the claim output from
  the failing job (`workflow_ref`, `environment`, `repository_owner`) against
  the registered values. Typical mistakes: wrong workflow filename
  (`publish-to-testpypi.yml` vs `publish-to-pypi.yml`), wrong environment name,
  or registering on the wrong index (pypi.org vs test.pypi.org). Publishers
  cannot be edited — delete and re-add.
- Job "Waiting" → pending manual approval in the `pypi` environment.
- Deprecation warnings in workflow runs → GitHub Actions Node runtime bumps;
  action majors live in `.github/workflows/*.yml`.

## Build/packaging conventions (PyPA user guide compliant)

- `[build-system]` → `setuptools >= 77.0.3` / `setuptools.build_meta` (PEP 639)
- `license = "MIT"` + `license-files`, `[project.urls]` (Homepage/Repository/
  Issues/Changelog), requires-python without upper bound
- Classifiers: no `License ::` classifier (conflicts with `License-Expression`)
- Only 4 runtime dependencies; never add stdlib-shadowing packages
  (`logging`, `pathlib`, etc.) as dependencies
- `dist/` and `fast_fig.egg-info/` are gitignored build artifacts; clean
  `dist/` before building
