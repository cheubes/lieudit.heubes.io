---
status: accepted
date: 2026-12-22
---

# Check the tone of memorial stories with a dedicated verifier

## Context and Problem Statement

Memorial places are kept whatever the date of their events, their stories follow a dedicated tone, and a person reviews every one of them before publication (ADR-0023). The build of 2026-12-17 counts 1,069 memorial places in Paris: about 2,140 stories to review, far more than any other part of the review.

The verifier judges whether each sentence is supported by its facts. It does not judge the tone: a sentence can be supported and still build suspense, ask a rhetorical question, or compare two events. Today, only the maintainer's review checks the memorial rules. The review of the stories the verifier doubts (ADR-0068) needs another check of these rules.

## Considered Options

* A second verifier, dedicated to the memorial rules, whose doubts go to the maintainer
* Keep the full review of memorial places
* Treat memorial places like the others, with the fact verifier only

## Decision Outcome

Chosen option: "A second verifier, dedicated to the memorial rules", because it checks the one thing that the fact verifier ignores, and leaves the maintainer only what it cannot settle.

- Every memorial place is kept, whatever the date of its events, and its stories follow the dedicated tone, as before.
- A story of a memorial place that the fact verifier does not reject goes to a memorial verifier, even when it doubts it: a new agent, with its own versioned instructions (`memorial-verifier-<n>.md`), which has seen neither the writing nor the fact verification. It judges the teaser and each sentence against the memorial rules of the writer, with the facts of the place: `compliant`, `not-compliant` or `uncertain`, with a reason.
- `not-compliant` rejects the attempt with its reasons, like a rejection of the fact verifier. `uncertain` puts the story in `needs-review` (ADR-0068). The story is `verified` when both verifiers accept it.
- The memorial verifier checks the places that are memorial before their writing, those whose fields or facts say so (ADR-0030). A place that is memorial only through the theme `war-and-resistance` is not written in the memorial tone, so it is not judged against it: its fact verification applies, as for any place.
- The evaluation set gets control errors of tone, planted in stories of memorial places, to measure the memorial verifier as the fact verifier is measured.

The other options were rejected for these reasons:

* The full review of memorial places would cost about 2,140 stories to read, against the goal of ADR-0068.
* With the fact verifier only, nothing would check the memorial rules, on the most sensitive subjects.

### Consequences

* Good, because the memorial rules are checked on every memorial story, by an agent that does nothing else.
* Bad, because a memorial story costs one more agent pass: about 1,070 places, so 2,140 more verifications for Paris.
* Bad, because a breach of tone that the memorial verifier does not see is published without a person having read it. The control errors of tone measure how often it misses one.
