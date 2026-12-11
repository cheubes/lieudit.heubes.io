---
status: accepted
date: 2026-12-10
---

# Load map data by geohash tiles

## Context and Problem Statement

The home page needs the places of the visible area, and "Around me" needs the places near a position, offline too. Paris alone has about 10,000 places; other cities would add more.

## Considered Options

* Static JSON files per geohash cell of precision 6, generated at build time
* One JSON file of all places
* A search index or an API

## Decision Outcome

Chosen option: "Geohash tiles of precision 6", because a cell of about 1.2 by 0.6 km holds tens of places, a position needs nine cells, the files cache well offline and scale to more cities.

The other options were rejected for these reasons:

* One file is simple for Paris alone but grows with every city and is heavy on mobile.
* An API needs a server.

### Consequences

* Good, because loading follows the reader's area.
* Bad, because markers at low zoom need a separate summary, the districts file.
