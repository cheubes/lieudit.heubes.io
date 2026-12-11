---
status: proposed
date: 2026-12-10
---

# Use the IGN Géoplateforme for maps and geocoding

## Context and Problem Statement

The site needs a base map, historical maps and address search; the pipeline needs batch geocoding. The site should call as few third-party hosts as possible, but tiles must come from a tile server.

## Considered Options

* IGN Géoplateforme for everything: Plan IGN vector tiles, historical WMTS layers, geocoding
* OpenStreetMap-based tiles (OpenFreeMap) and another geocoder
* Self-hosted tiles (PMTiles on GitHub Pages)

## Decision Outcome

Chosen option: "IGN Géoplateforme", because one public French provider, without key or account, serves today's map, the historical layers that are the visual signature of the site, and the address base; the reader's data goes to one public body only.

The other options were rejected for these reasons:

* Two providers would double the hosts and the privacy statement, and none has the historical layers.
* Self-hosted vector tiles of Paris are feasible but would not cover the historical layers, and add a heavy build step.

### Consequences

* Good, because one host is listed in the privacy section.
* Bad, because the site depends on the availability of one public service.
