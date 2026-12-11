---
status: accepted
date: 2026-12-10
---

# Exclude facts about living persons

## Context and Problem Statement

Wikidata links persons to places by residence (P551) or ownership (P127). Some of them are alive. Publishing where a living person lives or lived would expose their private life, and would break the GDPR, whatever the license of the source.

## Considered Options

* Keep a person fact only when the person's date of death (P570) is known; plaques keep the names they carry
* Keep person facts older than a fixed number of years
* No person facts at all

## Decision Outcome

Chosen option: "Only persons with a known date of death", because it is simple, verifiable in code, and keeps the many historical residents that make the stories worth reading.

The other options were rejected for these reasons:

* An age threshold misses living persons with old residence dates, and is arbitrary.
* No person facts at all would remove the richest part of the stories.

### Consequences

* Good, because no published page can locate a living person.
* Bad, because a dead person whose death is missing from Wikidata is left out too.
