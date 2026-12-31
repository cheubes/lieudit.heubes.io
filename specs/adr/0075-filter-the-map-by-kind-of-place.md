---
status: accepted
date: 2026-12-31
---

# Filter the map by kind of place

## Context and Problem Statement

With the 20 districts published, streets are 4,788 of the 6,441 places (74%), beside 946 plaques and 707 monuments. On the map they crowd out the other kinds, and they can fill the 20 places of "Around me" alone. The maintainer asks for a filter by kind of place. The functional specifications leave out filtering by theme, and say nothing of the kinds.

## Considered Options

* Three toggle buttons over the map, all on at first
* One exclusive choice: all, monuments, plaques or streets
* A drop-down menu
* A filter on the district pages

And for the choice of the reader: forget it when the page is left, or remember it in `lieudit:settings`.

## Decision Outcome

Chosen option: "Three toggle buttons over the map, all on at first", forgotten when the page is left, because one press hides the streets, and the buttons, which carry the shape and the color of the markers, are also the legend the map did not have.

- The filter applies to the place markers, to the counts of the district markers, and to the lists of "Around me" and of the address search. In the lists, it comes before the limit of 20: the reader gets the 20 nearest monuments, not the monuments among the 20 nearest places.
- At least one kind stays shown.
- When the filter hides every place within 500 m, the panel says so instead of saying that there is none.
- `/data/districts.json` gains the counts by kind. The published data does not change.
- The use of the filter is not measured: the events of FS-SITE-9 stay the same.

The other options were rejected for these reasons:

* An exclusive choice cannot show everything but the streets, probably the main use.
* A menu hides the feature, and the legend with it.
* The district pages already group their places by kind.
* A remembered filter, once forgotten by the reader, makes the site look almost empty.

### Consequences

* Good, because monuments and plaques can be found where streets are dense.
* Good, because the map gets a legend.
* Bad, because the buttons cover the top of the map, on two rows on the narrowest phones.
* Bad, because a reader who never wants the streets turns them off at each visit.
