---
status: accepted
date: 2026-12-18
---

# Recompute two slugs before the site goes live

## Context and Problem Statement

A slug is frozen at first publication, and a renamed place keeps it (ADR-0019). ADR-0061 renames eighteen published places. Sixteen slugs stay the same, since slugs hold no accent nor punctuation. Two would keep a name that is now wrong, for ever: `sorbonne-la-pa00088485` and `laurent-shwartz-5164`. They are in `data/published/slugs.json`, but the site is not live on its domain yet (step 16 of the implementation plan).

## Considered Options

* Recompute these two slugs once, before the site goes live
* Keep them, as ADR-0019 says

## Decision Outcome

Chosen option: "Recompute them once", because ADR-0019 protects links that readers have shared and search engines have indexed, and there are none yet.

The two entries are removed from `slugs.json` in the pull request of the data run that follows ADR-0061, and `export` computes them again from the new names. ADR-0019 is unchanged, and applies without exception once the site is live.

The other option was rejected for this reason:

* The misspelled name of a person would stay in a public URL, with nothing gained.

### Consequences

* Good, because the URLs match the names from the first day.
* Neutral, because the exception needs no code: `export` already gives a slug to a place that has none.
