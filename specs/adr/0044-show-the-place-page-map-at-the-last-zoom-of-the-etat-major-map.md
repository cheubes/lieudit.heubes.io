---
status: accepted
date: 2026-12-14
---

# Show the place page map at the last zoom of the État-major map

## Context and Problem Statement

The place page map started at zoom 17, with the three layers of ADR-0025. The Géoplateforme has no tile of the État-major map beyond its level 15, so at that zoom the map was unreadable: MapLibre counts its zoom levels in tiles of 512 px, the WMTS levels are in tiles of 256 px, so a tile of level 15 was shown eight times its size, not four as ADR-0025 says. Screenshots of the État-major map on a phone, at map zoom 14 to 17: unreadable at 17, blurred at 16, soft but readable at 15 (its tiles shown at twice their size), sharp at 14 but about 2.5 km wide, too wide to locate a place.

## Considered Options

* Zoom 15 for every layer, and no zoom beyond the last level of the visible layer
* A zoom per layer: 17 for today's map and the aerial photographs, 15 for the État-major map
* Zoom 16 for every layer
* Zoom 17, without the État-major map

## Decision Outcome

Chosen option: "Zoom 15 for every layer, and no zoom beyond the last level of the visible layer", decided by the maintainer, because the État-major map is readable, and the three periods are compared in the same frame, without any camera move when the reader switches layers.

The map's maximum zoom is the last level of the visible layer (19, 18, 15): no layer is shown at more than twice the size of its tiles. Switching to a layer whose last level is under the current zoom zooms out to it.

The other options were rejected for these reasons:

* A zoom per layer moves the camera at each switch, and the État-major map is no longer compared in the same frame as the others.
* At zoom 16, the État-major map is still blurred.
* Without the État-major map, the site loses its only layer of the 19th century, against FS-SITE-5.

### Consequences

* Good, because every layer is readable when it is shown, and the frame stays the same from one period to the next.
* Bad, because the first view covers about 1.2 km on a phone: the reader zooms in to see the streets around the place on today's map and the aerial photographs.
