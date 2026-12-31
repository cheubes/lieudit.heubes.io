---
status: accepted
date: 2026-12-31
---

# Refresh the installed site from its header

## Context and Problem Statement

Installed on the home screen, the site has no browser bar, so no reload button. The maintainer asks for a button that refreshes the page and its data.

A plain reload does not refresh everything. The pages come from the network first, but the tiles of places come from the copy of the device, renewed in the background for the next load, and the counts of the districts belong to the build of the service worker.

## Considered Options

* A button in the header of the installed site, that updates the worker, then reloads the page with its data from the network first
* The same button everywhere, browser tabs included
* Empty the caches, then reload
* A "new version available" message

## Decision Outcome

Chosen option: "A button in the header of the installed site", because it is where nothing else refreshes the page.

- The button asks for a new version of the worker, waits for it 5 s at most, then reloads the page.
- The page loaded this way asks for its data with a header of its own, `x-lieudit-refresh`, which the worker answers from the network, then from the stored copy after 3 s or on a failure. The cache mode `reload` alone is not a signal: the developer tools set it too.
- The map keeps its center, its zoom and its filter, by the rules of ADR-0078: when it is centered on the reader, it starts again on Paris.
- Offline, the button is hidden: it could refresh nothing.

The other options were rejected for these reasons:

* In a tab, the button repeats the one of the browser, and takes room in the header of a phone.
* Emptying the caches loses what was readable offline if the network fails at that moment.
* The message was already rejected (ADR-0045).

### Consequences

* Good, because the reader gets the current data in one press, without losing the offline content.
* Bad, because the button is out of reach while the map is expanded: the header is hidden (ADR-0076).
* Bad, because the button waits up to 5 s for a new version on a slow network.
* Bad, because the "Around me" list closes.
