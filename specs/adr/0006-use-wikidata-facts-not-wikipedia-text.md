---
status: proposed
date: 2026-12-10
---

# Use Wikidata facts, not Wikipedia text

## Context and Problem Statement

Wikipedia articles hold most of the anecdotes about Paris places. Their text is under CC BY-SA 4.0: stories derived from it would have to be shared under the same license, with attribution of the article's authors. Wikidata is CC0.

## Considered Options

* Wikidata statements and open datasets only; Wikipedia only linked
* Wikipedia text as input, stories under CC BY-SA
* Wikipedia text, without caring for the license

## Decision Outcome

Chosen option: "Wikidata statements and open datasets only", because the stories stay free of share-alike obligations, and structured statements are easier to verify than prose.

The other options were rejected for these reasons:

* CC BY-SA would bind the stories, and attribution to the article's authors is hard to state per sentence.
* Ignoring the license is not an option.

### Consequences

* Good, because licenses stay simple (ADR-0009).
* Bad, because stories have fewer anecdotes than Wikipedia would give.
