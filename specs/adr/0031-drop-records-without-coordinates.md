---
status: proposed
date: 2026-12-11
---

# Drop the records without coordinates instead of geocoding them

## Context and Problem Statement

The first draft geocoded the address of the records without coordinates, with the batch service of the Géoplateforme (ADR-0011). The proof of concept counted them: four monuments of Mérimée, out of 11,139 records that can become places. Three get a score above 0.8; the fourth, a tomb in the Montparnasse cemetery, is placed in the street of the same name with a score of 0.46.

## Considered Options

* Drop the records without coordinates, with the reason recorded
* Geocode their addresses in batch, with a cache in the work database

## Decision Outcome

Chosen option: "Drop the records without coordinates", because three places do not justify a module, a cache table, a source to credit, two acceptance criteria and a note on the place page.

The other option was rejected for this reason:

* Geocoding also brings wrong positions, which the score only partly reveals.

### Consequences

* Good, because every published position comes from a source, and `build` needs no network.
* Bad, because the tomb of Quatremère de Quincy, the apartment of Charlotte Perriand, the Nation metro station and the Maison internationale of the Cité universitaire have no page until Mérimée gives their coordinates.
* Neutral: a later source without coordinates would reopen the question. The address search of the site is not concerned (ADR-0026).
