---
status: proposed
date: 2026-12-10
---

# Generate content at build time and commit the results

## Context and Problem Statement

Stories could be generated on demand by the site, or ahead of time by a pipeline. On-demand generation needs a backend, cannot be checked before readers see it, and costs at each visit.

## Considered Options

* The pipeline writes and verifies on the maintainer's machine; verified results are committed to `data/published/`, the only input of the site build
* The site calls an LLM through a backend, with a cache
* The pipeline runs in CI at each build

## Decision Outcome

Chosen option: "Generate at build time and commit the results", because every published sentence is checked, and sampled by a person, before anyone reads it; the site stays static; the data is versioned and reviewable in pull requests.

The other options were rejected for these reasons:

* A runtime LLM cannot be reviewed before publication, needs a server and a key exposed to traffic.
* Generation in CI would spend money at each run and need the API key in CI (ADR-0013).

### Consequences

* Good, because published content is reproducible and auditable, line by line, in git history.
* Good, because the site build needs no secret.
* Bad, because new stories need a manual run and a data pull request.
