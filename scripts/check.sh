#!/bin/sh
# Runs every check of CI, in the same order, then the live tests. Stops at the first failure.
# lychee and gitleaks are skipped, with a warning, when they are not installed.
set -eu

cd "$(dirname "$0")/.."

step() {
    printf '\n== %s\n' "$1"
}

cd pipeline
step "Pipeline: lint"
uv lock --check
uv run ruff check . ../scripts
uv run ruff format --check . ../scripts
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
LIEUDIT_DATA_DIR=e2e/fixtures/published npm run build
npm run test:e2e

cd ..
skipped=""
step "Traceability"
python3 scripts/check_traceability.py
step "Links"
if command -v lychee > /dev/null; then
    lychee --offline --include-fragments --no-progress README.md CLAUDE.md './specs/**/*.md'
else
    skipped="$skipped lychee"
fi
step "Secrets"
if command -v gitleaks > /dev/null; then
    gitleaks git --redact --verbose
else
    skipped="$skipped gitleaks"
fi
step "Workflows"
uvx zizmor .github
step "Pipeline: live tests"
(cd pipeline && uv run pytest -m live)

if [ -n "$skipped" ]; then
    step "All checks passed, except those skipped for a missing tool:$skipped (brew install$skipped)"
else
    step "All checks passed"
fi
