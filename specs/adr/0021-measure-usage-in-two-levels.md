---
status: superseded by ADR-0073
date: 2026-12-10
---

# Measure usage in two levels

## Context and Problem Statement

The specifications excluded all analytics. Running the site well needs some feedback: which places are read, to prioritize review and regeneration, and how readers arrive (search engines, "Around me", address search). The site has no server, promises that the position never leaves the device, and sets no cookie. In France, the CNIL exempts audience measurement from consent only under strict conditions: a purpose limited to measuring the audience, information of the readers, no reuse of the data by the provider, a limited retention.

## Considered Options

* Two levels: search monitoring from launch (Search Console, Bing Webmaster Tools, verified by DNS), then, after launch and if needed, an aggregate cookieless measurement hosted in the EU, configured for the CNIL exemption
* No measurement at all
* A back-office of our own, with a server and a database
* A general analytics suite (Google Analytics and the like)
* Self-hosted open-source analytics (Umami, Matomo)

## Decision Outcome

Chosen option: "Two levels", because the first level answers the main question, how search engines show the place pages, without adding anything to the pages, and the second adds the missing knowledge at a small cost while keeping the privacy promises: no cookie, no identifier across visits, no position, and an opt-out. Plausible Analytics is proposed for the second level: cookieless, hosted in the EU by an EU company, open source, with custom events.

The other options were rejected for these reasons:

* No measurement leaves review and regeneration without priorities.
* A back-office of our own needs a server, authentication and full data protection duties, against ADR-0004.
* General analytics suites mostly fall outside the CNIL exemption, need a consent banner, and transfer data outside the EU.
* Self-hosting needs a server to run and secure, for a small benefit over a hosted EU service.

### Consequences

* Good, because search monitoring costs nothing and starts with the site.
* Good, because the measured events are fixed in code, so a free value such as a position or a search text cannot be sent by mistake (AC-SITE-23).
* Bad, because the second level adds a third-party host, a paid subscription (a few dollars per month for the expected traffic), and a section to keep accurate on the "About" page.
* Bad, because the service's default retention exceeds the 25 months the CNIL accepts: it must be set by hand (AC-SITE-27).
