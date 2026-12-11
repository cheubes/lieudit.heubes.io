---
status: accepted
date: 2026-12-10
---

# Hand-write the service worker, bundled with esbuild

## Context and Problem Statement

The PWA needs a service worker with a precache list of the build and a few caching strategies. Astro does not bundle service workers.

## Considered Options

* A service worker in TypeScript, bundled by a small script with esbuild after `astro build`
* An Astro PWA integration based on Workbox
* No service worker

## Decision Outcome

Chosen option: "Hand-written service worker", because the strategies are few and specific (no caching of geocoding, a trimmed tile cache), and a hand-written worker stays readable, typed and testable, with one small dev dependency.

The other options were rejected for these reasons:

* Workbox brings a large configuration surface for four strategies.
* Without a service worker there is no offline reading and no installation.

### Consequences

* Good, because every caching rule is explicit in one file.
* Bad, because cache versioning and trimming are maintained by hand.
