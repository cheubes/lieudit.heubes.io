---
status: accepted
date: 2026-12-17
---

# Keep the "Around me" list when the page is hidden

## Context and Problem Statement

"Around me" follows the position in the foreground only (ADR-0017): it stops on `visibilitychange` to hidden and on `pagehide`. It stopped as the button does: the list was emptied and the panel closed. A walker who locks the phone between two places, or switches to another app for a moment, came back to an empty home page, and had to start again and wait for a new position to see the list they were reading.

## Considered Options

* The following stops, the last list stays, with a message saying that the position is no longer followed, and the button starts again
* The list stays and the following starts again by itself when the page is shown again
* As before: the list is emptied and the panel closed

## Decision Outcome

Chosen option: "The following stops, the list stays", because the reader finds what they were reading, and the position is only asked again by their own gesture.

The other options were rejected for these reasons:

* Starting again by itself would ask the position without any gesture of the reader, against ADR-0017 ("started only by the button").
* Emptying the list loses the reading for a lock of the screen, the most common interruption in the street.

### Consequences

* Good, because the list survives a lock of the screen, with nothing stored: it stays in the memory of the page, as before.
* Good, because the position, the dot on the map and the heading are dropped as before, so ADR-0017 and AC-SITE-16 still hold.
* Bad, because the distances of the list are those of the last position. The message says that the position is no longer followed, and the arrows go back to north, which the note under the title says.
