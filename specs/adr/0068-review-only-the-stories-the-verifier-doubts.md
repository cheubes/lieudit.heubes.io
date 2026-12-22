---
status: accepted
date: 2026-12-22
---

# Review only the stories the verifier doubts

## Context and Problem Statement

Before a district is published, the maintainer reviews 50 stories per language, and `export` refuses the district until every one has a verdict and at most 2% of the sentences reviewed are faulty (ADR-0036). Every story of a memorial place is reviewed too (ADR-0023). Each review also gives an interest score.

On the 5th district, the maintainer gave 352 verdicts, all `ok`: not one faulty sentence. With no fault in 352 stories, the rate of faulty stories is below 1% at 95% confidence. At this rate, a sample of 50 stories per language finds nothing, and the review of the 19 other districts would take about 2,000 sampled stories and 2,000 memorial ones. The verifier, for its part, can only accept or reject: when its facts leave a sentence open, it rejects it, and the story is written again or lost.

## Considered Options

* The verifier says when it doubts, and the maintainer reviews only these stories
* Keep the sample and the publication gate
* Keep a small audit sample, without a gate
* No human review at all

## Decision Outcome

Chosen option: "The verifier says when it doubts", because a person then reads only what an agent could not settle, and the quality is measured where it can change: at each prompt or model change.

- The verifier gets a fourth verdict, `uncertain`, with a reason: the facts do not let it decide whether they support the sentence. A rejection wins over a doubt. A story with at least one doubt and no rejection takes the status `needs-review`: it is not published, and nothing else of the district waits for it.
- `lieudit review --district <id>` lists the stories of the district in `needs-review`. The maintainer's verdict settles them: `ok` makes the story `verified`, `error` makes it `rejected`, and the next `write` writes it again.
- No sample, no seed, no publication gate: `export` publishes the `verified` stories of the district.
- No interest score on the new verdicts: given only on doubtful stories, it would measure a biased sample. The scores already recorded stay, and `lieudit stats` still reports them for their runs.
- A drop in quality is watched by the evaluation set, run at each prompt or model change, whose control errors show a verifier that lets errors through, and by `lieudit stats`, which reports for each run the rate of doubts, the rejection rate of each attempt and the rate of unwritten stories.

The other options were rejected for these reasons:

* The sample and the gate would cost about 2,000 stories to read for the 19 other districts, to look for a rate that 352 verdicts could not find.
* A small audit sample can be forgotten, and at this rate it would find nothing.
* Without any human review, a doubt of the verifier can only reject the story: a sentence that may be true is lost, and the doubt is never settled.

### Consequences

* Good, because the maintainer reads a few stories per district instead of a hundred, and a doubt no longer costs an attempt.
* Good, because a district is published as soon as its run is complete.
* Bad, because a verifier that becomes lenient produces neither doubt nor rejection: only the control errors of the evaluation set show it, and only when a prompt or a model changes. The models are set by their full identifier and the prompts are versioned, so nothing else can change it.
* Bad, because the interest of the stories is no longer measured on the districts.
* Neutral, because `uncertain` is a change of the verifier prompt: `verifier-2` comes with its evaluation report.
