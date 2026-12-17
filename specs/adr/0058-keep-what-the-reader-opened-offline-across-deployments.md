---
status: accepted
date: 2026-12-17
---

# Keep what the reader opened offline across deployments

## Context and Problem Statement

Every cache of the service worker carried the build ID, and `activate` deleted the caches of other builds (ADR-0016). Each deployment that changed the shell, that is nearly each one, emptied all that a reader had stored: the place pages they had read, the tiles of places, and up to 2,000 tiles of the Plan IGN. Step 18 deploys one district at a time: a reader would lose their offline content some twenty times, the map backgrounds included, and FS-SITE-6 ("place pages and map data already visited are readable offline") would only hold until the next deployment.

## Considered Options

* Only the shell belongs to a build: pages, hashed files, tiles of places and map tiles outlive the deployments, and the hashed files that no stored page loads any more are deleted
* Only the map tiles and the tiles of places outlive the deployments
* Only the map tiles outlive the deployments

## Decision Outcome

Chosen option: "Only the shell belongs to a build", because it is the only one that keeps FS-SITE-6 true after a deployment, for the stories as for the map.

The other options were rejected for these reasons:

* Keeping the tiles alone still loses each place page read, which is what a reader opens offline first.
* Keeping the map tiles alone saves the heaviest cache, but loses the pages and the places of the map.

### Consequences

* Good, because a page read before a deployment still reloads offline, with the styles and scripts of its own build: at activation, the hashed files of the earlier shell move to the cache of hashed files, and those that no stored page loads, directly or through its scripts, are deleted.
* Good, because the tiles of places are revalidated as before, and a tile that answers 404, a cell left without places, leaves the cache: a removed place does not outlive its file.
* Bad, because the caches of pages and hashed files have no limit of entries: they grow with the pages read, within the quota the browser gives the site.
* Bad, because the caches of the current format carry the build ID: the deployment of this change empties them one last time.
