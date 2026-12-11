---
status: proposed
date: 2026-12-10
---

# Keep the LLM and live calls out of CI, with synthetic fixtures

## Context and Problem Statement

Tests need source extracts and LLM outputs. Real ones contain copyrighted or personal data in some fields, change over time, and the LLM costs money and needs a key.

## Considered Options

* Synthetic fixtures for unit and e2e tests; live tests against real services, run locally only; no API key in CI
* Real extracts committed as fixtures
* LLM calls in CI with a secret

## Decision Outcome

Chosen option: "Synthetic fixtures, live tests local only", because CI stays free, deterministic and without secret, as in qobuz-mcp; live tests catch source format changes on the maintainer's machine.

The other options were rejected for these reasons:

* Real extracts drift and may carry personal data from inscriptions.
* A key in CI widens its exposure and costs at each push.

### Consequences

* Good, because CI needs no secret.
* Bad, because a source format change is only caught by a local run.
