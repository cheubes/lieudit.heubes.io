---
status: accepted
date: 2026-12-17
---

# Let the page scroll over the place page map

## Context and Problem Statement

The map of the place page lies in the middle of the page, between the story and the nearby places, and takes the whole width of a phone. MapLibre takes the scroll wheel to zoom and one finger to pan: a reader who scrolls down the page with the wheel, or with a finger on a phone, zooms or moves the map as soon as the pointer or the finger passes over it, and the page stops scrolling. The audit of 2026-12-16 found it on both.

## Considered Options

* Cooperative gestures of MapLibre: the wheel and one finger scroll the page, Ctrl or ⌘ with the wheel, or two fingers, move and zoom the map, and a message says so at the first gesture
* The scroll wheel turned off, one finger still moving the map
* A frozen map: neither wheel nor dragging, only the zoom buttons

## Decision Outcome

Chosen option: "Cooperative gestures", because the page scrolls on every device and the map stays explorable, with the gestures that other sites use for embedded maps.

The other options were rejected for these reasons:

* Turning the wheel off leaves one finger to the map: on a phone, where most readers are, the map still catches the scroll.
* A frozen map no longer lets the reader look around the place on the old maps, which is what the section is for (FS-SITE-5).

### Consequences

* Good, because the story, the map and the sources read as one page.
* Good, because the zoom buttons, the keyboard and the layer control are unchanged.
* Bad, because the reader learns a gesture from the message, which covers the map for a moment. Its three texts are translated, and it keeps the contrast of the site in a card on `--color-surface` (`style-guide.md`).
* Neutral, because the map of the home page, which fills its area, keeps the usual gestures.
