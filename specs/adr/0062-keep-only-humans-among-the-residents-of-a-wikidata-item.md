---
status: accepted
date: 2026-12-18
---

# Keep only humans among the residents of a Wikidata item

## Context and Problem Statement

The residents of a place are the Wikidata items whose residence (P551) it is, and the pipeline took each of them for a person. Wikidata also gives a residence to animals: the Jardin des Plantes had five, from the ménagerie, such as the giraffe Zarafa, published as "Y a résidé : Zarafa" among the persons linked to the place. No story cites them. Over the whole of Paris, 19 residents are not humans. For the owners (P127), the query already says whether the owner is a human.

## Considered Options

* Keep only humans, and record the others as dropped
* A new kind of fact for animals, with their species

## Decision Outcome

Chosen option: "Keep only humans", because the rules of persons, the date of death first (ADR-0022), make no sense for an animal.

The other option was rejected for this reason:

* It needs a new fact kind, a template, translations, and a rule for living animals, for a handful of facts in one or two places.

### Consequences

* Good, because a fact of the kind `person` is about a person.
* Good, because the drop is recorded with its reason, like the others.
* Bad, because Zarafa, a true story of the Jardin des Plantes, is told only if another source does.
* Neutral, because an answer downloaded before this change does not say who is a human: its residents are treated as persons until the next `fetch`.
