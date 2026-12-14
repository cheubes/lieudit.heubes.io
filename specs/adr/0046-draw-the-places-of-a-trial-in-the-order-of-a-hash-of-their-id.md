---
status: accepted
date: 2026-12-14
---

# Draw the places of a trial in the order of a hash of their ID

## Context and Problem Statement

`lieudit write --limit <n>` keeps `n` places of those left to write. It took the first ones in the order of their ID, so the monuments (`mh-…`) came first, then the plaques, then the streets. Before the first data run, the maintainer scores the stories of 30 places of the 5th district (step 15 of the implementation plan). Ten are already scored, all monuments, and the next twenty would have been monuments too, while 154 of the 252 eligible places of the district are streets and 67 are plaques. The eligibility threshold (ADR-0029) mostly affects streets and plaques, whose facts are thin: scores given to monuments only cannot steer it.

## Considered Options

* The first places in the order of the SHA-256 of their ID
* A `--kind` option, combined with `--limit`
* A random draw with a seed kept in the work database
* The first places in the order of their ID

## Decision Outcome

Chosen option: "The first places in the order of the SHA-256 of their ID", because it mixes the kinds in about their share of the district, draws the same places from one call to the next without any state to keep, and changes one function.

The other options were rejected for these reasons:

* A `--kind` option leaves the choice of the mix to each trial and adds an option, and the order inside a kind stays the order of the IDs.
* A random draw with a seed gives the same mix, with a seed to store for nothing: a run fixes its list of stories when it starts.
* The order of the IDs gives monuments only, in the 5th district, to any trial of fewer than 31 places.

### Consequences

* Good, because a trial is a sample of every kind: in the 5th district, the next 20 places are 13 streets, 5 plaques and 2 monuments.
* Good, because a second trial goes on with the next places in the same order, those already written being left out.
* Neutral, because the batches of a run keep the order of the IDs: only the choice of the places changes.
