---
status: accepted
date: 2026-12-14
---

# Activate the service worker at once and take control of the open pages

## Context and Problem Statement

A newly installed service worker waits, by default, until every page it could control is closed, and it does not control the page that registered it until that page is reloaded. On a first visit, the reader opens the home page, runs "Around me" and opens a place page: without control of the first page, the tiles and the map backgrounds loaded on it are never cached, and are missing offline (FS-SITE-6). After a deploy, a waiting worker would keep the previous build in control until every tab is closed.

## Considered Options

* `skipWaiting` at install and `clients.claim` at activation
* The default lifecycle: control from the next load
* A "new version available" message that asks the reader to reload

## Decision Outcome

Chosen option: "`skipWaiting` at install and `clients.claim` at activation", because the first visit is then cached as soon as the worker is active, and a new build takes over without any action from the reader.

The other options were rejected for these reasons:

* The default lifecycle leaves the first visit out of the cache, which is when a reader in the street is most likely to lose the connection afterwards.
* A reload message adds an interface and a decision for the reader, for a site whose pages are independent documents.

### Consequences

* Good, because what the reader saw on the first visit is readable offline.
* Bad, because a page opened before a deploy is then served by the new worker: a hashed file of the previous build that it loads later, absent from the caches and from the server, fails. The pages load their scripts at once, except the place page map, which also fails without a worker after a deploy.
