---
status: accepted
date: 2026-12-10
---

# Render maps with MapLibre GL JS

## Context and Problem Statement

The site displays vector tiles, raster historical layers, and thousands of markers.

## Considered Options

* MapLibre GL JS
* Leaflet with raster tiles
* OpenLayers

## Decision Outcome

Chosen option: "MapLibre GL JS", because it renders the Plan IGN vector style natively, draws thousands of markers as GPU layers, and is open source (BSD-3-Clause).

The other options were rejected for these reasons:

* Leaflet would use raster tiles only and DOM markers, slow with thousands of points.
* OpenLayers is capable but heavier to style for this use.

### Consequences

* Good, because markers stay fluid on mobile.
* Bad, because it is a large library: it is loaded only on the pages that show a map.
