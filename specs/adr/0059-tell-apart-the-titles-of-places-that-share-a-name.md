---
status: accepted
date: 2026-12-17
---

# Tell apart the titles of places that share a name

## Context and Problem Statement

The title of a place page is `<place name>, <district> | Lieu-dit`. A plaque is named after its subject, and two plaques can share one: the two plaques "Ecole rue Saint-Jacques" stand at 30 and 250 bis rue Saint-Jacques, and the two plaques "Constantin Brâncuși" at 9 bis rue Jean de Beauvais, one a tribute in French, the other in Romanian, in the church. Their pages had the same title and the same `h1`: search engines see duplicate titles, and a reader cannot tell the results apart. The case will come back as the site covers Paris.

## Considered Options

* When another published place has the same name, the title gives the address instead of the district, and the start of the inscription when the address is shared too
* Merge the plaques of the same subject at the same address into one place
* Leave the titles as they are

## Decision Outcome

Chosen option: "The address in the title when the name is shared", because it gives every page its own title without touching the data, the slugs or the stories.

The other options were rejected for these reasons:

* Merging plaques needs a new rule of the pipeline, takes a published slug away (ADR-0019) and writes stories again, for two places today.
* Leaving the titles would let the duplicates grow with each district.

### Consequences

* Good, because the titles are computed at build time from the published places: a new duplicate is told apart without any work.
* Good, because the addresses that the plaques source writes in capitals are shown as on a street sign ("9 bis rue Jean de Beauvais").
* Bad, because the start of an inscription comes from capitals without accents, put in lower case: proper names lose their capital ("Hommage a constantin brancusi…").
* Neutral, because the `h1` keeps the name: the address is shown under it, as on every place page.
