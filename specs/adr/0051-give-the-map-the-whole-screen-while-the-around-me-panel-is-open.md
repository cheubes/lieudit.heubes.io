---
status: accepted
date: 2026-12-15
---

# Give the map the whole screen while the "Around me" panel is open

## Context and Problem Statement

On mobile, the "Around me" panel is a bottom sheet over the map, and its peek height must show the count and the first result (`style-guide.md`). The map was 60% of the screen high, under the introduction, the button and the search field, and the sheet lived inside it. A place card is about 220 px high on a phone, and the title, the note on north and the summary above it about 170 px: the peek height needs about 450 px, where the whole map had 506 px on a 390 × 844 screen and 400 px on a 375 × 667 one. Even fully expanded, the sheet showed one card at most, and none on the smaller screen.

## Considered Options

* While the panel is open, the map fills the screen, the page scrolls to it, and the panel gets a close button
* While the panel is open, the page scrolls so that the button and the search field stay at the top, and the map takes the rest of the screen

## Decision Outcome

Chosen option: "The map fills the screen, and the panel gets a close button", because it gives the sheet the whole height of the screen: the peek height shows the first card on both screens measured, and the expanded sheet two cards and a half on the larger one.

The other option was rejected for this reason:

* The button and the search field take about 150 px: on a 375 × 667 screen, the peek height would leave a strip of map of about 70 px, and the expanded sheet would show a card and a half.

### Consequences

* Good, because the walker sees the map and the list without scrolling the page.
* Good, because the close button also closes the list of an address, which no control closed before.
* Bad, because the "Arrêter" / "Stop" button and the search field leave the screen while the panel is open: the close button stands in for the first, and the reader scrolls up to search again.
* Bad, because the heights of the sheet are fixed values: a card with a long name and a long teaser can still go past the peek height on a small screen.
