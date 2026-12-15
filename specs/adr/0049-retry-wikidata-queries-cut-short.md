---
status: accepted
date: 2026-12-15
---

# Retry the Wikidata queries cut short

## Context and Problem Statement

ADR-0034 sends a Wikidata query again after HTTP 429, 502, 503 or 504, and fails at once on any other error, a truncated answer among them, on the grounds that a truncated answer comes from a query too slow, which has to be fixed rather than repeated. ADR-0048 brings the queries from about 21 to about 39. On 2026-12-14, three downloads in a row failed, each on one query: a truncated answer to P571, a connection reset by the endpoint, and a truncated answer to the namesakes' P69. Run alone, these queries answered in 4 to 6 s, far from the 60 s limit: the endpoint had cut them short for a moment, as it refuses others with HTTP 502. Each failed download had cost up to four minutes, and the whole source had to be downloaded again.

## Considered Options

* Also send a query again, twice at most, after a truncated answer or a broken connection
* Keep failing at once, and let the maintainer run `fetch` again
* Read the namesake properties in fewer queries

## Decision Outcome

Chosen option: "Also send a query again after a truncated answer or a broken connection", because these failures pass like the refusals of ADR-0034, and their number grows with the number of queries.

The other options were rejected for these reasons:

* Running `fetch` again by hand repeats every query of the source for one that failed, and makes each update of the data a matter of luck.
* Fewer, larger queries go against the rule of one property per query, which keeps each of them under the 60 s limit.

### Consequences

* Good, because a lasting failure still stops the source, after three attempts, and keeps the previous files.
* Bad, because a query that is too slow is now tried three times before it fails: up to three minutes more, where ADR-0034 failed at once. The warning logged at each attempt names the query.
* Bad, because a broken network, not only a broken answer, also costs two retries before `fetch` fails.
