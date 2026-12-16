---
status: accepted
date: 2026-12-16
---

# Sort the Wikidata statements before numbering their facts

## Context and Problem Statement

A fact ID ends with its rank among the facts of its source for the place, and `data-model.md` promises that it stays the same as long as the source record does not change. The input hash of a story covers the IDs of its facts: a new ID makes the story stale, and it is written and reviewed again. The Wikidata endpoint answers a query with its rows in any order, and the adapter numbered the statements in that order. Between the downloads of 2026-12-14 and 2026-12-15, 72 places of Paris had Wikidata facts that had only changed places, and 23 published places would have seen their story become stale at the next `fetch` with no change in their facts.

## Considered Options

* Sort the statements of each property before they give facts
* Keep the IDs already published, and number the new facts after them
* Change nothing until the next data run that rewrites these places anyway

## Decision Outcome

Chosen option: "Sort the statements of each property before they give facts", because the IDs then depend only on the statements, and a build stays reproducible from the downloaded sources alone. The rows are sorted on all their values, in a fixed order of their names.

The other options were rejected for these reasons:

* Keeping the published IDs needs a memory of past publications in the build: the IDs would depend on the history of `data/published/`, not on the sources, and a new district would follow other rules than the 5th.
* Waiting leaves every `fetch` until then free to make stories stale at random, and the 5th district is the only one to pay for the change while there is only one.

### Consequences

* Good, because downloading the same statements again gives the same fact IDs: between the two downloads above, no place has facts that only moved.
* Bad, because the change renumbers once the Wikidata facts of 105 of the 282 published places: their 210 stories are written and reviewed again, in a data run of their own.
* Bad, because a statement added or removed by Wikidata still shifts the ranks after it, as in any other source: the promise of `data-model.md` holds only while the record does not change.
