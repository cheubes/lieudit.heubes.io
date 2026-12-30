---
status: accepted
date: 2026-12-30
---

# Write again the unwritten stories on request

## Context and Problem Statement

After step 18, the 20 districts are published, but 11 eligible places are left out: each has one story rejected three times, so `unwritten` for that language, and a place is published only if both languages are `verified` (AC-WRITE-10). They are in the 3rd, 4th, 6th, 10th, 12th, 14th (two), 15th, 18th (two) and 20th districts.

An `unwritten` story is settled like a verified one: a new run of its district takes it again only when its facts change. No command writes it again, so these places stay off the site until a source changes them, with no end date.

For nine of the eleven stories, the three rejections hit different sentences, for different reasons: a fact read too far by the verifier, a number absent from the facts, two sentences in one item. The retry writer had the reasons twice and failed elsewhere each time, so a new writing from the facts alone has a chance a fourth attempt would not have. The other two fail the namesake check (ADR-0047) at nearly every attempt: `street-14339` (voie ET/20) three times out of three, and `street-15399` (place des Combattantes et Combattants du sida) twice out of three. Writing them again is unlikely to change that.

## Considered Options

* A `--unwritten` option of `write`: a new run of the district also takes its `unwritten` stories, from attempt 1
* At each new run of a district, take its `unwritten` stories again
* A fourth and fifth attempt with the reasons, by raising the limit of attempts
* Publish these places in the language whose story is verified
* Leave the places out until their facts change

## Decision Outcome

Chosen option: "A `--unwritten` option of `write`", because the maintainer decides when the tokens are spent, sees the stories counted in the dry run, and each story goes through the same writing, verification and review as any other.

- `lieudit write --district <id> --unwritten` starts a run that also takes the `unwritten` stories of the district whose facts are unchanged. Like `--lang` and `--limit`, the option only counts when the run starts; `--dry-run` with it counts these stories.
- Each one is written again from attempt 1, from its facts only, as a first writing: neither the rejected stories nor their reasons are in the writer input. It has three attempts again, and ends `verified`, `needs-review` or `unwritten`, like any story.
- The attempts of the earlier run stay in the work database. The new run replaces the status of the story.
- The runs of the districts concerned are written as a wave (ADR-0070), then exported in one data pull request, with the output of `lieudit stats` and the maintainer's verdicts on the doubtful stories.
- The two stories that fail the namesake check are written again with the others. If they end `unwritten` again, a correction of the check or of their facts is a separate decision.

The other options were rejected for these reasons:

* Taking them at each new run spends three attempts again at every run of the district, without the maintainer asking, even for a story that fails for the same reason each time.
* More attempts change AC-WRITE-09 for every story of every run, and the retry writer already had the reasons twice for each of these stories.
* Publishing a place in one language breaks AC-WRITE-10: the French and English sites would differ.
* Leaving them out keeps 11 places off the site, while a run of 11 stories costs about 165,000 tokens by the estimate of `config.py`.

### Consequences

* Good, because a place left out by the luck of the writing can return to the site, at the maintainer's request.
* Good, because the dry run counts these stories before any token is spent.
* Bad, because a story can be written again without end, as long as the maintainer asks: each new run is one more decision.
* Bad, because `lieudit stats` counts the attempts of both runs, so its rejection rates by attempt mix the first writing of a district with these writings again.
