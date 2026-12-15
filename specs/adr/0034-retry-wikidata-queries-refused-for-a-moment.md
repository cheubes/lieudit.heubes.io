---
status: superseded by ADR-0049
date: 2026-12-11
---

# Retry the Wikidata queries refused for a moment

## Context and Problem Statement

The specifications allowed no retry inside a run: a failed download fails `fetch` for its source, and the maintainer runs it again. Every source takes one request, except Wikidata, which takes about 20. Its endpoint answers HTTP 502 to about one query in 35, whatever its size, and accepts the same query a few seconds later. At that rate, close to half of the downloads would fail for nothing, after up to five minutes, and the live tests would often fail with them.

## Considered Options

* Send a Wikidata query again, twice at most, after an HTTP status that means "not now" (429, 502, 503, 504)
* Keep failing at the first error
* Retry every request of every source

## Decision Outcome

Chosen option: "Send a Wikidata query again, twice at most", because it absorbs the passing refusals of the only source that needs it, without hiding anything else.

The other options were rejected for these reasons:

* Failing at once makes the maintainer do by hand, for the whole source, what the program can do for one query.
* The other sources take one request each, and did not fail: a retry there would only delay a real error.

### Consequences

* Good, because a lasting failure still stops the source, after three attempts, and keeps the previous files.
* Good, because a query that is too slow is not retried: it has to be fixed, not repeated.
* Bad, because a run takes up to 30 s longer for each refused query.
