---
status: accepted
date: 2026-12-31
---

# Keep the view of the map in the tab

## Context and Problem Statement

A reader who opens a place from the map and comes back finds the map on all of Paris again: the page is rebuilt, unless the browser kept it whole in its back/forward cache, which nothing guarantees. The place page has no way back to the map but the "Paris" link of its breadcrumb. The maintainer asks for a button, and for the zoom and the position of the map to be kept, with this button and with the back button of the browser.

While "Around me" follows the reader, the center of the map is their position, which must never be stored (ADR-0017).

## Considered Options

* Keep the view in `sessionStorage`, with the place opened instead of a center near the reader
* Keep the view in the URL
* Rely on the back/forward cache
* A button that calls `history.back()`

## Decision Outcome

Chosen option: "Keep the view in `sessionStorage`", because it works from any place page of the visit, stays on the device, and disappears with the tab.

- The view is kept when the page is left: center, zoom, kinds shown, map expanded or not.
- When the center is within 100 m of a position of the reader, or of a point the map was centered on to follow them, the place just opened is kept instead. Without a place opened, the view is forgotten. The same holds while the map is moving.
- It is read on a back or forward navigation, and from the "Back to the map" button. A reload, or the logo, starts again on Paris.
- A reader who lands on a place page gets the map centered on that place.
- The "Around me" list is not brought back when the page is rebuilt: it would need the position.
- The "About" page says what is kept.

This narrows two points of earlier decisions, which otherwise hold: the filter by kind (ADR-0075) and the expanded map (ADR-0076) were forgotten when the page was left. They are now kept for a return to the map, and still forgotten by a reload.

The other options were rejected for these reasons:

* The URL goes to the history and to shared links, sometimes with the position of the reader.
* The back/forward cache restores everything when it works, but browsers drop it without notice.
* `history.back()` leads to the previous place, not to the map, after a second place page.

### Consequences

* Good, because the reader explores place after place without losing the map.
* Good, because the position is still never stored (AC-SITE-47).
* Bad, because after "Around me", the map comes back centered on the place opened, up to 500 m from the reader.
* Bad, because the center kept may be an address the reader searched. It stays on the device, until the tab is closed.
