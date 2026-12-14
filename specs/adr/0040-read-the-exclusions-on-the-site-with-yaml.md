---
status: accepted
date: 2026-12-14
---

# Read the exclusions on the site with `yaml`

## Context and Problem Statement

The site's content validation checks that no excluded place appears in `places.jsonl` (`data-model.md`, section 7). This catches an exclusion added to `exclusions.yml` without the export that removes the place. The site had no YAML parser among its dependencies.

## Considered Options

* The `yaml` package, as a dependency of the site
* No exclusions check on the site: the pipeline alone checks them, at export
* The YAML parser of `@astrojs/internal-helpers`, already installed with Astro

## Decision Outcome

Chosen option: "The `yaml` package", because it has no dependency of its own, it was already in the lock file through `@astrojs/check`, and it keeps the check where the build can stop a forgotten export.

The other options were rejected for these reasons:

* Without the check, a place excluded since the last export would still be published.
* `@astrojs/internal-helpers` is an internal package of Astro, without a stable interface.

### Consequences

* Good, because the build fails on an excluded place, whatever the state of the last export.
* Bad, because the site has one more dependency to keep up to date.
