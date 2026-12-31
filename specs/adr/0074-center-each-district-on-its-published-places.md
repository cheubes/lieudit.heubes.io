---
status: accepted
date: 2026-12-31
---

# Center each district on its published places

## Context and Problem Statement

The `centroid` of a district places its marker on the map, and centers the view after a click on that marker or from the link of the district page. It was the geometric centroid of the polygon of `paris-districts`, a choice the specifications did not state.

The polygons of the 12th and 16th districts include the Bois de Vincennes and the Bois de Boulogne, which hold few places. In the 12th, the centroid falls in the wood, more than 2 km from most places: on a map of 390 × 600 px at zoom 15, the view after a click shows none of its 322 places.

## Considered Options

* The median position of the published places of the district
* The mean position of the published places
* The centroid of the polygon without the woods
* Centers set by hand for the 12th and 16th districts

## Decision Outcome

Chosen option: "The median position of the published places", because the reader lands where there is something to read, and a few places in the woods do not move it.

- `centroid` is the median longitude and the median latitude of the published places of the district, computed again at each export.
- A district without published places keeps the centroid of its polygon.
- The attribute keeps its name: the format of the published files does not change.

By an estimate on the published data, with the same view, a click shows 37 places in the 12th district instead of 0, 47 in the 16th instead of 12, and 1,217 over the 20 districts instead of 1,016.

The other options were rejected for these reasons:

* The mean gives close results, but the places in the woods still pull it: 260 m from the median in the 12th.
* Removing the woods needs a new source for their outlines, to correct two districts.
* Centers set by hand are an exception to maintain, with no rule behind them.

### Consequences

* Good, because one rule covers the 20 districts, with no new source.
* Bad, because the name `centroid` no longer says exactly what the value is.
* Bad, because the other centers move too, by up to 540 m (18th), and an export can move a center slightly when places are added or removed.
