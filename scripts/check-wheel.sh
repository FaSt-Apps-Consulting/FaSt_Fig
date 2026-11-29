#!/usr/bin/env bash
# Copyright (c) 2026 Fabian Stutzki
# Validate existing distributions without rebuilding or changing them.
set -euo pipefail
cd "$(dirname "$0")/.."

directory="${1:-dist}"
shopt -s nullglob
wheels=("$directory"/*.whl)
sdists=("$directory"/*.tar.gz)
if (( ${#wheels[@]} != 1 || ${#sdists[@]} != 1 )); then
    printf 'Expected exactly one wheel and one sdist in %s\n' "$directory" >&2
    exit 2
fi

scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
uv venv "$scratch/venv"
uv pip install --python "$scratch/venv/bin/python" "${wheels[0]}"
MPLBACKEND=Agg "$scratch/venv/bin/python" -I scripts/smoke_wheel.py
