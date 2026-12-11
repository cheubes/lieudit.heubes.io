---
status: proposed
date: 2026-12-11
---

# Use Wikidata to enrich places only

## Context and Problem Statement

Wikidata was to play two roles: add facts to monuments, and create places of its own (kind `site`), from an allowlist of classes. The proof of concept found 21,143 candidate items in Paris, with a median of one fact of 30 characters. With an allowlist of 47 classes, 87 of them have enough facts for a story, among them works kept inside museums. Wikidata also names residents for about 350 current streets, which no rule attached to the `street` places.

## Considered Options

* Wikidata only adds facts, to monuments through their Mérimée reference and to current streets through their name and position; no `site` kind
* The same, plus `site` places from an allowlist of classes
* Wikidata adds facts to monuments only

## Decision Outcome

Chosen option: "Wikidata only adds facts, to monuments and to current streets", because the residents of a street answer the first question of the guide, who lived here, and the `site` places would be less than 2% of the total.

The other options were rejected for these reasons:

* The `site` places would need an allowlist to maintain and a way to tell outdoor works from those inside museums, for 87 places.
* Without the streets, most of the persons Wikidata links to a place would be lost.

For monuments, the end date (P576) is not read: in the pilot, it made a story say that a standing building had disappeared, since an item can describe an institution and its building together.

### Consequences

* Good, because every place comes from an official dataset, with one kind and one marker less.
* Bad, because vanished buildings and statues known to Wikidata only have no page; and a resident of a street is known without the house number.
