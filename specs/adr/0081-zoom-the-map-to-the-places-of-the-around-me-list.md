---
status: accepted
date: 2027-01-01
---

# Zoom the map to the places of the "Around me" list

## Context and Problem Statement

"Around me" and the address search open the map at zoom 16, whatever the list holds. The list shows up to 20 places within 500 m, and its last place is about 180 m away in dense areas, about 370 m away elsewhere. The maintainer asks for a zoom consistent with the places listed.

On 1,200 positions drawn near the 6,441 published places, with the panel at its first height, the map shows on average this share of the places listed:

| Screen | Zoom 16 | Zoom chosen from the list, 15 to 17 |
|---|---|---|
| Phone, 390 × 844 | 45% | 93% |
| Small phone, 375 × 667 | 25% | 68% |
| Desktop | 89% | about 100% |

These figures leave out the kind filter, which covers the top of the map on a phone.

## Considered Options

* The closest zoom that shows every place of the list, centered on the reader, between 15 and 17
* The same, down to zoom 14, with the place markers drawn from zoom 14
* The frame of the places, without the reader at the center
* A fixed zoom of 15

## Decision Outcome

Chosen option: "The closest zoom that shows every place, centered on the reader, between 15 and 17", because the map then answers the list, and the reader keeps their place at the center.

- The zoom is chosen on start, on "Recenter", when the filter by kind changes the list, and when missing tiles arrive. A walk moves the map without changing the zoom.
- Once the reader has moved or zoomed the map, it keeps their zoom until "Recenter" or the next start.
- The address search does the same: it shows the same list.

The other options were rejected for these reasons:

* From zoom 14, nearly every place would be in sight, but the markers would overlap, and the map would load more tiles, everywhere and not only around the reader.
* The frame of the places gains little room, and moves the reader away from the center, where the map follows them.
* A fixed zoom of 15 is too wide in dense areas and on a desktop.

### Consequences

* Good, because most of the places listed are in sight without touching the map.
* Good, because turning kinds off, which brings farther places into the list, widens the map with it.
* Bad, because on a small phone the farthest places can stay out of sight: under zoom 15, the map shows the counts of the districts instead of the places.
* Bad, because the map can move twice on start, first to the reader, then to the zoom of the list, when its places take time to load.
