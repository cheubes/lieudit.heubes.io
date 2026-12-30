---
status: accepted
date: 2026-12-30
---

# Measure the audience with GoatCounter, without its script

## Context and Problem Statement

ADR-0021 chose to measure usage in two levels: search monitoring from launch, then an aggregate cookieless measurement hosted in the EU, configured for the consent exemption of the CNIL, with Plausible Analytics proposed for the second level. Search monitoring runs since launch. At step 17, Plausible's current offer does not fit:

- it is paid, and the maintainer wants a free measurement, even if it takes a simple implementation of our own;
- its data policy says "There's no retention limit on your site stats": the retention cannot be set, and the only deletion is a reset of all the statistics at once, while the CNIL exemption needs a retention of 25 months at most;
- custom properties are a Business plan feature, so the `layer-change` event could not carry the ID of its layer on the cheapest plan.

The two levels of ADR-0021, and its reasons, still hold. Only the service of the second level and the way the site calls it change.

## Considered Options

* GoatCounter, hosted offer, called by a module of the site, without its script
* GoatCounter with its script, `count.js`
* Plausible Analytics, Starter plan, with a reset of the statistics every 24 months and one event per layer
* Umami Cloud, free Hobby plan
* An endpoint of our own on the free plan of Cloudflare Workers, with a D1 database restricted to the EU

## Decision Outcome

Chosen option: "GoatCounter, called by a module of the site, without its script", because it is free, hosted in the EU (Hetzner, in Finland and Germany), stores neither the IP address nor an identifier, sets nothing on the reader's device, and deletes its data after a retention set by the site owner (31 days to 5 years). Called without its script, it runs no third-party code in the pages, and every parameter it receives is chosen in our code.

- `src/lib/analytics.ts` sends each page view and event with `navigator.sendBeacon` to the `/count` endpoint of the site's GoatCounter code, the same request `count.js` makes, with only these parameters: the path or the event name, the event mark, the origin of a referrer from another site, the screen width, the bot signal `count.js` computes, and a random value against caches. Never the query string, the fragment or the title of the page.
- Events are counted as named paths, one name per event, and one per historical layer (`layer-change-today`, `layer-change-aerial-1950`, `layer-change-etat-major`): no event carries a property.
- The opt-out is a key of our own in `localStorage`, `lieudit:not-counted`, read by `analytics.ts` before each request. GoatCounter's own switch, `#toggle-goatcounter`, belongs to `count.js`, which the site does not load.
- The service is set to a retention of 760 days, a private dashboard, and the collection of the referrer, screen size, country and visits only, without browser, system, region or language.

The other options were rejected for these reasons:

* `count.js` is a third-party script in every page, and sends the query string of the page by default: it would need options to stay within AC-SITE-23, for little less code.
* Plausible costs a subscription, and a reset every 24 months would bring the statistics back to nothing each time, by hand.
* Umami Cloud does not say whether a free site can choose its EU servers, its company is in the United States, and collection stops for the month when the quota is reached.
* An endpoint of our own is the back-office ADR-0021 rejected: code to write and secure, a dashboard to build, with a company in the United States.

### Consequences

* Good, because the measurement costs nothing, and the retention of 25 months at most is enforced by the service itself.
* Good, because no third-party code runs in the pages, and the fixed names of the events keep a free value out of every request (AC-SITE-23).
* Bad, because the service is run by one person and funded by donations: if it stops, the statistics are lost, not the site, and the measurement is chosen again.
* Bad, because the site copies the request of `count.js`: if GoatCounter changes its endpoint, page views stop being counted until `analytics.ts` follows.
