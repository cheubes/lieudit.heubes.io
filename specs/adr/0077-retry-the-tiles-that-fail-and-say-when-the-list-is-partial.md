---
status: accepted
date: 2026-12-31
---

# Retry the tiles that fail, and say when the list is partial

## Context and Problem Statement

"Around me" loads the tile of the position and its eight neighbors (ADR-0015). When one of them fails, on an unstable mobile network for instance, the list is built from the others. The panel said so only when no place at all was found: otherwise the nearest places could be missing without a word, until the next position. For a reader who stands still, or for the list of an address, that next position may never come.

## Considered Options

* Retry by itself, and say that the list may be incomplete when the failure lasts
* Say it at the first failure, with a "Try again" button
* Show no list until every tile is loaded

## Decision Outcome

Chosen option: "Retry by itself, and say it when the failure lasts", because most failures are short, and the reader, who walks, has nothing to do.

- A failed tile is asked again 2 s later, then every 10 s as long as the list needs it. The tiles already loaded are not asked again.
- Offline, no retry is sent: the return of the network starts them again.
- The message comes at the second failure in a row, so that a short cut does not make it flash, or at once when the device is offline.
- No retry once the position is no longer followed because the page is hidden (ADR-0057).

The other options were rejected for these reasons:

* A button asks the reader to do what the site can do alone.
* Waiting for every tile hides places that are already there, and gives nothing offline, where the list uses the tiles already loaded (AC-SITE-17).

### Consequences

* Good, because the list repairs itself.
* Good, because the reader knows when a nearer place may be missing.
* Bad, because for the first two seconds a partial list looks complete.
* Bad, because offline the message shows even when the missing tile is an empty cell: it has no file, so nothing tells it from a failure.
