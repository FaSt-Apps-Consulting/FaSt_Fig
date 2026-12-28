#!/usr/bin/env bash
# Copyright (c) 2026 Fabian Stutzki
# Shared verification entry point for local use and every CI provider.
set -euo pipefail
cd "$(dirname "$0")/.."

profile="${1:-locked}"
if (( $# )); then
    shift
fi

case "$profile" in
    lint)
        uv sync --locked
        uv run --no-sync ruff check .
        uv run --no-sync ruff format --check .
        exit
        ;;
    locked)
        uv sync --locked
        ;;
    minimum)
        uv sync --resolution lowest-direct --no-build
        ;;
    latest)
        uv sync --upgrade --no-build
        ;;
    *)
        printf 'Usage: bash scripts/check.sh {lint|locked|minimum|latest} [pytest arguments]\n' >&2
        exit 2
        ;;
esac

export MPLBACKEND=Agg
uv run --no-sync ty check fast_fig
if [[ "$profile" == locked ]]; then
    uv run --no-sync pytest "$@"
else
    # Pixel baselines describe the locked renderer; native behavior runs in every profile.
    uv run --no-sync pytest --ignore=tests/test_references.py "$@"
fi
