---
status: proposed
date: 2026-12-11
---

# Suggest addresses with the geocoding search endpoint

## Context and Problem Statement

The address search needs suggestions as the reader types, restricted to Paris. The Géoplateforme offers two endpoints: `completion` and `search` with `autocomplete=1`.

## Considered Options

* `search` with `autocomplete=1`, `index=address,poi` and `citycode=75056`
* `completion` with `terr=75`

## Decision Outcome

Chosen option: "`search` with `autocomplete=1`, `index=address,poi` and `citycode=75056`", because it answers from the first letters ("pan" gives Panthéon), finds points of interest as well as addresses, and accepts the code of Paris as a whole.

The other options were rejected for these reasons:

* `completion` gave nothing for "pan", "rue de la p" or "place de l'etoile" in the proof of concept, and takes the department, not the city.

### Consequences

* Good, because a single request answers with addresses and points of interest, already ranked.
* Bad, because partial street names such as "bd saint g" still give nothing: the reader has to type a whole word.
