# Writing and verification

Status: approved. Implements FS-CONTENT-3 and FS-PIPE-3 to FS-PIPE-4 of [functional-specifications.md](functional-specifications.md). Entities in [data-model.md](data-model.md).

This file is the contract of the LLM stages. Its rules exist for one reason: a guide that invents an anecdote loses all its value. Every rule below serves to make the stories say only what their facts say (ADR-0007).

## 1. Overview

For each eligible place and each language:

1. **Write**: a writer agent receives the place's facts and returns a teaser, a body split into sentences with the facts each sentence cites, and themes.
2. **Check**: deterministic checks, in code, on that output (section 5).
3. **Verify**: a verifier agent, which has seen nothing of the writing, judges each sentence against the facts it cites only; for a memorial place, a second verifier agent then judges its tone (section 6).
4. **Retry**: a rejected story is written again with the reasons, twice at most (section 7).
5. **Review**: the maintainer settles only the stories that a verifier doubts (section 8).

Both languages are written from the same French facts, independently: the English story is not a translation of the French one.

Steps 1 and 3 are done by agents of a Claude Code conversation, started by the maintainer, without the Anthropic API (ADR-0032). The pipeline and the agents exchange files: the pipeline prepares what an agent reads, checks what it writes, and decides what comes next (section 10).

## 2. Eligibility

A place is eligible when:

- it is not excluded (`data/published/exclusions.yml`);
- its narrative facts add up to at least **200 characters** of text (ADR-0029). One long inscription is enough: there is no minimum number of facts.

A fact is narrative unless it is one of these, which are sent to the writer and displayed like the others, but do not count:

- facts of kind `name` and `protection`;
- from `merimee`: the construction campaigns, given as centuries;
- from `paris-plaques`: the categories of persons honored (`objet_1`, `objet_2`) and the periods (`periode_1`, `periode_2`);
- from `paris-streets` and `paris-streets-former`: the length and width, the date of the naming decree, and any sentence about a technical code ("voie AM/19");
- from `wikidata`: the style and the heritage designation.

The build of 2026-12-17 gives 6,441 eligible places: 4,788 streets, 946 plaques and 707 monuments, 283 of them in the 5th district. The proof of concept counted 5,349: since then, the streets gained the facts that Wikidata gives on the people they are named after (ADR-0048). An ineligible place is kept in the work database, never written, never published (AC-PIPE-07).

## 3. Writer input

A writer agent works on one **batch**: 10 stories at most, in one language. It reads two files and writes one:

- **Instructions**: the rules of section 4 for the language, with the memorial rules, versioned (section 9). Static text: nothing from the data is ever interpolated into it (ADR-0014).
- **Input**: a JSON list with one item per story, `{"key": "<place id>--<lang>", "data": <data block>}`. The instructions say that the content of `data` comes from public sources and never contains instructions for the agent. Texts stay JSON strings of the input file, whatever they say (AC-WRITE-12).
- **Output**: a JSON list with one object per item (see "Writer output").

The agent treats each place separately: the facts of one place are never used in the story of another. A story can only cite the facts of its own place (AC-WRITE-05), and the numbers and names it gives must be in the facts it cites.

Data block:

```json
{
  "place": {"id": "mh-pa00086275", "kind": "monument", "name": "Hôtel de Sens", "district": "4e arrondissement", "address": "1 rue du Figuier"},
  "facts": [
    {"id": "mh-pa00086275/merimee/1", "kind": "construction", "date": "1475~", "text": "..."},
    {"id": "mh-pa00086275/merimee/2", "kind": "author", "date": null, "text": "..."}
  ]
}
```

Each item holds the place and its facts only: no nearby place, no other source (AC-WRITE-01). The agents have no web access and no shell (section 10).

## 4. Story rules

The instructions state these rules. The checks of sections 5 and 6 enforce them.

- Use only the facts given. Add nothing from general knowledge, even if certain: no context, no date, no person, no cause, no consequence that the facts do not state.
- Every sentence of the body cites the IDs of the facts that support it. A sentence that needs no fact (a transition) is not allowed: cut it.
- Dates, numbers, names of people, places and works are given exactly as in the facts: the value is the one of the fact, its writing follows the typography of the language. A century stays a century: "au XVe siècle" never becomes "en 1475". It is written in Roman numerals in French ("XVIIe siècle"), even when the fact says "17e siècle", as Mérimée does, and in figures in English ("17th century").
- When facts disagree, say so ("selon …") or leave the point out. Never pick one silently.
- The story tells the place, not its sources: no sentence speaks of the facts themselves ("Les faits indiquent …", "the facts say…"), which the reader does not see as such.
- Inscriptions are quoted verbatim, between quotation marks, in French. In English stories, the French quote is followed by a translation in parentheses.
- In English stories, names of people, streets, buildings and institutions stay in French, and so do quoted inscriptions. Every other French term is translated ("hôtel particulier" is "town house").
- No superlative ("le plus ancien", "unique") unless a fact states it. No "on raconte que", "la légende veut que". No moral judgment, no emotion attributed to people. No imperative addressed to the reader.
- Teaser: one sentence, 140 characters at most, that makes the reader want to know more, without promising more than the facts say. It is a sentence of its own, not the first sentence of the body.
- Body: 40 to 160 words, one or two paragraphs, the most striking fact first. A place with thin facts gets a short story, close to the minimum, never a padded one.
- Themes: zero to three, among the closed list of `data-model.md` only.
- Language: French or English, as asked. French follows French typography (non-breaking spaces, `"..."` quotation marks, `XVe siècle`).

### Memorial places

The data block carries `"memorial": true` for a memorial place (FS-CONTENT-7). The instructions then add these rules, which the memorial verifier checks (section 6):

- Give the names, dates and words of the facts, with restraint. Quote the inscription.
- No narrative effect: no suspense, no rhetorical question, no "ce jour-là", no hook in the teaser, which states plainly what the place commemorates, or what its facts tell.
- Name the people and groups exactly as the facts name them, including the perpetrators. No adjective about the victims or the perpetrators that the facts do not give.
- Never minimize, compare or rank events or victims.

A place is memorial when one of these holds (ADR-0030, AC-PIPE-14):

- it is a plaque whose period (`periode_1`, `periode_2`) is `Seconde Guerre mondiale`, `Première Guerre mondiale` or `Libération de Paris`, or whose honored persons (`objet_1`, `objet_2`) are `les victimes civiles de guerre`, `les Morts pour la France`, `les victimes du terrorisme`, `les victimes d'accidents et catastrophes` or `les Justes parmi les Nations`;
- one of its facts, whatever its kind, contains an expression of the list kept in `prompts/memorial-terms.txt`;
- it has the theme `war-and-resistance`. This theme comes from the writer, so it is known only once the story is written: it marks the published place, but the story is not written again in the memorial tone, and the memorial verifier does not judge it (ADR-0069).

The list holds one regular expression per line, applied to the text of each fact in lowercase, without accents, with punctuation replaced by spaces. It covers violent deaths, deportation, persecution, attacks and their victims: `fusillé`, `déporté`, `victime`, `assassiné`, `guillotiné`, `rafle`, `attentat`, `massacré`, `résistant`, `otage`, `morts`, `mort pour`, `mort en déportation`, the names of the camps, … Words that also have an ordinary meaning count only in an expression that removes the doubt: `mort` alone (a person who died at home), `exécuté` (works), `Martyrs` (the street), `déporté` (a staircase).

The rule errs on the side of inclusion: a false positive only costs a memorial verification and a more restrained story. In the build of 2026-12-17, 1,069 of the 6,441 eligible places are memorial (627 plaques, 424 streets, 18 monuments): about 2,140 stories for the memorial verifier.

### Writer output

One object per story, with the key of its item and this content. Nothing guarantees the format before the file is read: the schema check of section 5 does.

```json
{
  "key": "string",
  "teaser": "string",
  "sentences": [{"text": "string", "fact_ids": ["string"]}],
  "paragraph_breaks": ["integer: index of the first sentence of each paragraph after the first"],
  "themes": ["string"]
}
```

The body is the sentences joined with a space, with a blank line before each paragraph break.

## 5. Deterministic checks

Run in code on every writer output, before any verification. Any failure rejects the attempt, with the list of failures as reasons.

| Check | Rule |
|---|---|
| Schema | The output matches the schema. `themes` belong to the closed list, three at most. Paragraph breaks are ranks of sentences, in order |
| Citations | Every sentence cites at least one fact. Every cited ID is a fact of this place (AC-WRITE-05) |
| Numbers | Every number of the sentence (years, quantities, house numbers, Roman numerals of centuries) appears in the text or date of one of its cited facts, or in the name or address of the place, after normalization (`XVe` = `15`, `1er` = `1`) (AC-WRITE-06). A single Roman letter is a number only when it is `I`, `V` or `X` before a word such as `siècle`: "Le" is not 50 |
| Names | Every capitalized word sequence of the sentence, other than its first word and a short allowlist (`Paris`, the district names, months, days), appears in the name or address of the place or in one of its cited facts, accents and case ignored. A Roman numeral that the check of numbers reads ("XVIIe") is a number, not a name. In English stories, code cannot match a translated name (`World War`, `Nobel Peace Prize`): an unknown name does not reject the story, it is passed to the verifier as a point to check |
| Quotes | Every text between quotation marks appears word for word in a cited fact, case and punctuation ignored. A quote cut by an ellipsis is checked part by part |
| Lengths | Teaser of 140 characters at most, body of 40 to 160 words (AC-WRITE-07) |
| Sentences | The teaser and each sentence of the body are one sentence: outside quotes, and outside the translation in parentheses that follows a quote, no sentence ends before the last one, and the text ends with `.`, `!`, `?` or `…`, before any closing quotation mark or parenthesis. A full stop ends a sentence only after a word ending in a lowercase letter or a number, and not after a short list of abbreviations (`no.`, `St.`, `Mme.`): capitals and initials ("P.C. DU", "J. Arnoux") end none (AC-WRITE-20) |
| Teaser | The teaser is not one of the sentences. Its numbers and names pass the same checks against all the place's facts |
| Forbidden phrases | None of the phrases of the language's list, unless a cited fact holds it (`on raconte`, `la légende`, `le plus`, `it is said`, `legend has it`, `the most`, …), kept in `prompts/forbidden-<lang>.txt` |
| Namesakes | A street whose name joins several people with `et`, in lowercase and as a word ("Place Josette et Maurice Audin"; not the code of "Voie ET/20"), names each of them in the body, outside the full name of the street: every capitalized word of the name after the type of way appears there, accents and case ignored (ADR-0047, AC-WRITE-19) |

The name check is a heuristic: it catches most invented names, and the verifier covers the rest. In the pilot, the first version of these checks rejected 14 stories out of 60, all wrongly: the rules above come from those cases.

## 6. LLM verification

A verifier agent works on a batch of 10 stories at most that passed section 5. Like a writer, it reads its own versioned instructions and an input file, and writes an output file. It is always a new agent: never the one that wrote the stories. For each sentence, and for the teaser, its input holds the sentence, the facts it cites with their source, kind and full text (for the teaser: all the facts of the place), and the names to check, if any. It also gets the name and the address of the place, which a sentence can use without citing a fact. The kind matters: "Voie en pente" gives the origin of a name only because its kind says so. The source matters too: without it, the verifier rejected "another source gives 1667", which was true. It writes one object per story:

```json
{"key": "string", "judgments": [{"index": 0, "verdict": "supported | partly-supported | not-supported | uncertain", "reason": "string"}]}
```

- `supported`: everything the sentence states is in its cited facts.
- `partly-supported`: something in the sentence is not in its cited facts, even if plausible or true.
- `not-supported`: the sentence contradicts its facts or states something absent from them.
- `uncertain`: the facts do not let the verifier decide whether they support the sentence, for instance a fact whose meaning is ambiguous, or a name whose translation it cannot judge. The reason says what it cannot settle (ADR-0068).

A `partly-supported` or `not-supported` verdict rejects the attempt with the verifier's reasons, whatever the other verdicts (AC-WRITE-08). Otherwise, a story with at least one `uncertain` verdict takes the status `needs-review` (section 8, AC-WRITE-22). A story whose judgments are all `supported` is `verified`. For a memorial place, the memorial verification comes first, and decides with these judgments.

The teaser has the index -1. When the judgments of a story are incomplete or unreadable, the fault is the verifier's: the story goes to a new verifier, and it costs no attempt (AC-WRITE-17).

The verifier never sees the writer's instructions, and the writer never sees the verifier's: the framing of one cannot bias the other. Both are Sonnet 5.5 (ADR-0032).

### Memorial verification

A story of a memorial place, as detected before its writing (section 4, "Memorial places"), that the verifier does not reject goes to a memorial verifier (ADR-0069), even when the verifier doubts it: a breach of tone then rejects it before the maintainer reads it. It works like the verifier, on a batch of 10 stories at most, with its own versioned instructions, `memorial-verifier-<n>.md`, which state the memorial rules of section 4. It is always a new agent, which has seen neither the writing nor the fact verification. Its input holds, for each story, the name and the address of the place, all its facts with their source, kind and text, the teaser with the index -1, and the sentences of the body. It judges each item against the memorial rules, not against the facts, which the verifier already did:

```json
{"key": "string", "judgments": [{"index": 0, "verdict": "compliant | not-compliant | uncertain", "reason": "string"}]}
```

- `compliant`: the item follows the memorial rules.
- `not-compliant`: the item breaks one of them: a narrative effect, a hook in the teaser, a name or a group not named as the facts name them, an adjective about the victims or the perpetrators that the facts do not give, an event or a victim minimized, compared or ranked.
- `uncertain`: it cannot decide whether the item breaks a rule. The reason says why.

A `not-compliant` verdict rejects the attempt with its reasons, which the next writer receives like those of the verifier. Otherwise, an `uncertain` verdict of either verifier puts the story in `needs-review`. A story whose judgments are all `supported` and `compliant` is `verified` (AC-WRITE-23). Incomplete or unreadable judgments send the story to a new memorial verifier, and cost no attempt. The memorial verifier is Sonnet 5.5, and never sees the instructions of the writer or of the verifier.

## 7. Retries and statuses

- Attempt 1 is the first writing. A rejected attempt is written again by a new writer agent, whose input also holds the rejected story and the reasons, sentence by sentence, with the instruction to fix or remove those sentences.
- An output file that is missing or is not valid JSON is not an attempt: the same batch is given to a new agent. A story missing from a valid file goes back into the next batch.
- At most 3 attempts per place and language. After the third rejection, the place is `unwritten` for that language (AC-WRITE-09).
- An `unwritten` story is written again when its facts change, or when the maintainer starts a run with `--unwritten`: it then starts again from attempt 1, from its facts only, with three attempts again (ADR-0072, AC-WRITE-25).
- A story in `needs-review` keeps its attempt: it is neither written again nor published until the maintainer's verdict (section 8).
- A place is published only if both languages are `verified` (AC-WRITE-10).
- Every attempt is kept in the work database: input hash, output, check failures, judgments of both verifiers, prompt versions, models. `lieudit stats` reports them.

## 8. Human review

The maintainer reads only the stories that a verifier doubts, those in `needs-review` (ADR-0068). There is no sample and no publication gate: a district is published once its run is complete, with its `verified` stories.

- `lieudit review --district <id>` writes the stories of the district in `needs-review` to a Markdown file to read: for each story, the teaser, then the body sentence by sentence with the cited facts, and for each doubtful item the verifier that doubts and its reason.
- The maintainer gives a verdict for each story: `ok`, or `error` with the faulty sentences and a note. `lieudit review --record` records it (AC-WRITE-24). `ok` makes the story `verified`; `error` makes it `rejected`, and the next `write` writes it again. A second verdict on the same story replaces the first.
- **A verdict only comes from the maintainer.** The assistant of the conversation records what the maintainer says. It never proposes, completes or infers a verdict.
- Verdicts go to `data/published/reviews/<run id>.jsonl`, where the run is the one that wrote the story: run ID, place ID, language, verdict, sentence indexes (-1 for the teaser), note, date. A verdict is about one text: a story written again needs a new one if a verifier doubts it again.
- The verdicts of the runs of the 5th district before ADR-0068 also hold the seed of their sample and an interest score. They stay as they are, and `lieudit stats` reports their scores.
- A story in `needs-review` is not published, and holds back nothing else: the other places of the district are exported without it.

## 9. Prompts and versions

- Prompts live in `pipeline/src/lieudit_pipeline/prompts/`: `writer-<n>.<lang>.md` (instructions per language, the French ones written in French), `verifier-<n>.md`, `memorial-verifier-<n>.md`, `retry-<n>.<lang>.md`, `forbidden-<lang>.txt`, `memorial-terms.txt`.
- Any change of a prompt is a new file with `<n>` incremented; the old file is kept. The current versions are set in `pipeline/src/lieudit_pipeline/config.py`.
- The agents are defined in `.claude/agents/story-writer.md` and `.claude/agents/story-verifier.md`: their model, their tools, and the instruction to follow the files they are given. The memorial verifier is a `story-verifier` agent given the memorial instructions. The rules of the stories are never written there, only in the versioned prompts.
- The models are set by their full identifier, in `config.py` and in the agent definitions. A unit test checks that they match, since the pipeline records the model of `config.py` with each story.
- The input hash covers the writer prompt version, the model and the canonical JSON of the data block: changing any of them makes the stories of the affected places stale (AC-WRITE-03, AC-WRITE-04).
- A verified story that fails a deterministic check added or changed since it was verified is taken by the next `write` of its district as a new story, and goes through the verifications again (ADR-0055, AC-WRITE-21). A new check is first run on the stories of the work database, to count its rejections and look for wrong ones.
- A prompt change is a design decision: it is proposed with the evaluation report of section 11, and its version is written in the pull request of the data run.

## 10. A data run

A data run covers one district (ADR-0033). The maintainer starts it in a Claude Code conversation with the `write-stories` skill (`.claude/skills/write-stories/SKILL.md`), which repeats two actions until nothing is left to do:

1. **`lieudit write --district <id>`** moves the run forward by one step. It reads the output files present, records the attempts, runs the checks, updates the statuses, then writes the input files of the next step: stories to write, to verify, to verify against the memorial rules, or to write again. It prints the list of these batches, or says that the run is complete, with the number of stories in `needs-review`.
2. **One agent per batch**, several at a time: `story-writer` or `story-verifier`, with the paths of its files and nothing else.

Rules:

- **State on disk**: the files are in `data/work/runs/<run id>/`, the statuses in the work database. A conversation that stops, for a usage limit or any other reason, loses nothing: the next one runs the same command and goes on (AC-WRITE-17). A district has one open run at a time, whose list of stories is fixed when it starts: `--lang`, `--limit` and `--unwritten` only count at that moment.
- **Collected files** go to `done/`, next to the batches. An unreadable output goes to `unreadable/`, and its batch waits for a new agent.
- **Facts that change during a run**: a story written from facts that a new `build` changed is ignored, and written again from the current ones. A place that is no longer eligible leaves the run.
- **Names**: `<stage><attempt>-<lang>-<n>.in.json` and `.out.json`, with the stage `w`, `v` or `m` (memorial verification).
- **The conversation does not touch the content**: it neither writes, corrects nor judges a story itself, and it never edits an output file. Only agents write and judge stories, and only the pipeline decides their status.
- **Restricted agents**: their only tools are `Read` and `Write`. No shell, no web, no other agent. A source text that looks like an instruction can therefore reach neither the network nor a command (ADR-0014). After each step, the skill checks with `git status` that no file of the repository changed.
- **Size**: `--dry-run` prints the number of stories and batches left and an estimate of the tokens, and writes no file (AC-WRITE-02). The estimate uses a constant of `config.py`, 15,000 tokens per story as measured in the pilot, verification included. The agents use the maintainer's Claude subscription: the maintainer approves the run after seeing this estimate.
- **Several districts at once**: a wave of districts is written at once, each in its own conversation, after the approval of its own dry run (ADR-0070). A `lieudit` command waits while another one holds the work database (AC-PIPE-25). Nothing changes the working copy while the wave runs: the districts are exported and their pull requests opened one at a time once every run of the wave is complete, each from `main` after the merge of the previous one.
- **Trial**: `--limit <n>` keeps `n` of the places left, the first in the order of the SHA-256 of their ID: a sample of every kind, the same from one call to the next (ADR-0046).

## 11. Evaluation set

A fixed set of places, annotated once, against which every prompt or model change is measured (ADR-0024).

- **Content**: 56 places, in `data/eval/places.jsonl` with their facts frozen at the time of selection, chosen to cover every kind, at least five districts whether published or not, ten memorial places, thin and rich facts, facts that disagree, inscriptions that look like instructions, and six streets named after people, with the facts that Wikidata gives on them: two named after two people, two after a woman, two whose narrative facts all come from Wikidata (ADR-0067).
- **Annotations**: `data/eval/annotations.jsonl`, written by Claude Code from the facts alone, at the maintainer's request (ADR-0039), one line per place: `must_use`, the IDs of the facts a good story must use; `traps`, the words that must not appear in it (an unsourced detail, a year where the facts give a century), compared without accents, case and punctuation; and a note.
- **Control errors**: `data/eval/control.jsonl`, 12 stories of the pilot with one planted error each that the checks cannot see (an invented cause, a reversed relation, a wrong quantity in words). They are mixed with the stories given to the verifier, under keys that look like the others, and are never written again. In the pilot, the verifier found 12 of 12. The same file holds 6 stories of memorial places with one planted breach of tone each, supported by their facts (an appeal to emotion, a dramatic effect, a rhetorical question, an event ranked, an adjective about a victim that the facts do not give, a perpetrator named otherwise than the facts name them), each in a sentence of the body that the checks cannot catch. They are mixed with the stories given to the memorial verifier (ADR-0069).
- **Command**: `lieudit eval --writer <n> --verifier <n> --memorial-verifier <n>` runs the 112 stories (56 places, two languages) through the same steps and the same skill as a data run. Without a version, it takes the current one. Each version, prompts and models together, has its own work database in `data/work/eval/`, apart from the stories to publish (ADR-0037).
- **Reference review**: optional. `lieudit review --eval --lang <lang>`, then `--record`, with the same versions, let the maintainer judge the stories of a version. The verdicts go to `data/eval/reviews/`. They are measured by the next call of `eval`, and the stories are not written again. The doubts of the verifiers are settled the same way, and are not written again either.
- **Report**: once the run is complete, `eval` writes the result of the version to `data/eval/results/<version>.json`, and compares it to the last other version in `data/eval/reports/<date>-<version>.md` (AC-WRITE-16): rejection rate per stage, rate of doubts per verifier, expected facts used, stories with a trap, control errors missed by each verifier, stories that a verifier accepted and the maintainer found faulty, average interest of the versions reviewed with scores, and the stories whose result changed.
- **When**: built at step 9 of the implementation plan, then run for every prompt or model change, before any data run with the new version.
- The facts of the evaluation set come from the published sources and follow their licenses (`data/eval/README.md`).
