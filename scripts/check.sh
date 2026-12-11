#!/bin/sh
# Runs every local check, in the order of CI. Stops at the first failure.
set -eu

cd "$(dirname "$0")/.."

step() {
    printf '\n== %s\n' "$1"
}

cd pipeline
step "Pipeline: lint"
uv lock --check
uv run ruff check .
uv run ruff format --check .
step "Pipeline: types"
uv run mypy
step "Pipeline: tests"
uv run coverage run -m pytest -m "not live"
uv run coverage report

cd ../site
step "Site: install"
npm ci
npx playwright install chromium
step "Site: types"
npm run check
step "Site: unit tests"
npm test
step "Site: build"
npm run build
step "Site: end-to-end tests"
npm run test:e2e

step "All checks passed"
