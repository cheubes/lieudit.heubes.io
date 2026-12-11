---
status: proposed
date: 2026-12-11
---

# Identify plaques by index and inscription hash

## Context and Problem Statement

Place IDs must be stable and unique, since slugs, reviews and exclusions rest on them. The identifier of the plaques dataset, `index_plaque`, is not unique: 193 plaques share the value 1, and 26 other values are used two or three times.

## Considered Options

* `index_plaque` when a single record has it, otherwise `index_plaque` and a short hash of the inscription and the address
* A hash of the inscription and the address for every plaque
* The position of the record in the export

## Decision Outcome

Chosen option: "`index_plaque` when a single record has it, otherwise `index_plaque` and a short hash of the inscription and the address", because it keeps the identifier of the source wherever it works, and gives a stable one elsewhere. The address is part of the hash because two school plaques share both their index and their inscription.

The other options were rejected for these reasons:

* A hash everywhere would change the ID of any plaque whose transcription is corrected, not only of the ambiguous ones.
* The position changes whenever a record is added or removed.

### Consequences

* Good, because 2,373 plaques keep the identifier of the source.
* Bad, because correcting the transcription or the address of one of the 246 others changes its ID, and a plaque whose index becomes shared changes ID too: both appear as a new place.
