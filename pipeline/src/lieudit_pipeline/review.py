"""The human review: what the maintainer reads, and the verdicts they give.

Verdicts come from the maintainer only. Nothing here proposes or completes one.
"""

import hashlib
import json
import random
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

import duckdb
from pydantic import Field

from lieudit_pipeline import config
from lieudit_pipeline.db import read_eligible_places, read_facts
from lieudit_pipeline.llm.run import current_stories, open_run
from lieudit_pipeline.models import Fact, Language, Model, Place, Story, StoryStatus, Theme

TEASER = -1
# The scope of the evaluation set, where a district has its identifier.
EVALUATION = "eval"


class ReviewError(ValueError):
    """The review cannot do what was asked."""


class VerdictKind(StrEnum):
    OK = "ok"
    ERROR = "error"


class Verdict(Model):
    """What the maintainer said of one story. `seed` is null outside a random sample."""

    run_id: str
    seed: int | None
    place_id: str
    lang: Language
    verdict: VerdictKind
    sentences: tuple[int, ...]
    interest: int = Field(ge=1, le=3)
    note: str
    date: str

    @property
    def key(self) -> str:
        return f"{self.place_id}--{self.lang}"


@dataclass(frozen=True)
class Reviewed:
    """The stories of a district with the verdict of each one that has it."""

    places: Mapping[str, Place]
    stories: tuple[Story, ...]
    verdicts: Mapping[str, Verdict]

    def memorial(self, place_id: str) -> bool:
        """A place filed as memorial by the build, or by the theme of one of its stories."""
        themes = {
            theme for story in self.stories if story.place_id == place_id for theme in story.themes
        }
        return self.places[place_id].memorial or Theme.WAR_AND_RESISTANCE in themes


def read_reviewed(connection: duckdb.DuckDBPyConnection, district: str | None) -> Reviewed:
    stories = current_stories(connection, district)
    all_verdicts = read_verdicts(story.run_id for story in stories)
    return Reviewed(
        places={place.id: place for place in read_eligible_places(connection, district)},
        stories=tuple(stories),
        # A verdict is about one text: a story written again needs a new one.
        verdicts={
            story.key: all_verdicts[story.run_id, story.key]
            for story in stories
            if (story.run_id, story.key) in all_verdicts
        },
    )


# Verdicts


def read_verdicts(run_ids: Iterable[str]) -> dict[tuple[str, str], Verdict]:
    verdicts = {}
    for run_id in set(run_ids):
        path = verdicts_path(run_id)
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                verdict = Verdict.model_validate_json(line)
                verdicts[run_id, verdict.key] = verdict
    return verdicts


def verdicts_path(run_id: str) -> Path:
    return config.VERDICTS_DIRECTORY / f"{run_id}.jsonl"


def record_verdict(
    connection: duckdb.DuckDBPyConnection,
    key: str,
    kind: VerdictKind,
    interest: int,
    sentences: Sequence[int],
    note: str,
) -> Verdict:
    """Write the verdict of the maintainer. A second verdict on the same story replaces it."""
    # A story rejected here can be found again, to correct a verdict.
    statuses = (StoryStatus.VERIFIED, StoryStatus.REJECTED)
    stories = {story.key: story for story in current_stories(connection, None, statuses)}
    story = stories.get(key)
    if story is None:
        raise ReviewError(f"no verified story for {key}")
    if unknown := sorted(set(sentences) - set(range(TEASER, len(story.sentences)))):
        raise ReviewError(f"{key} has no sentence {', '.join(map(str, unknown))}")
    if (kind == VerdictKind.ERROR) != bool(sentences):
        raise ReviewError("an error names its faulty sentences, and only an error does")

    scope = read_scope(connection, story.run_id)
    district = None if scope == EVALUATION else scope
    refuse_open_run(connection, district)
    seed = read_seed(connection, scope, story.lang)
    if seed is not None:
        same_language = [
            other
            for other in current_stories(connection, district, statuses)
            if other.lang == story.lang
        ]
        sample = draw_sample(same_language, seed, config.REVIEW_SAMPLE_SIZE)
        seed = seed if key in {other.key for other in sample} else None
    verdict = Verdict(
        run_id=story.run_id,
        seed=seed,
        place_id=story.place_id,
        lang=story.lang,
        verdict=kind,
        sentences=tuple(sorted(set(sentences))),
        interest=interest,
        note=note,
        date=datetime.now(UTC).date().isoformat(),
    )
    verdicts = {other.key: other for (_, _), other in read_verdicts([story.run_id]).items()} | {
        key: verdict
    }
    path = verdicts_path(story.run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = (dump_line(verdicts[other]) for other in sorted(verdicts))
    path.write_text("".join(lines), encoding="utf-8")
    if scope != EVALUATION:
        # The next run writes a rejected story again. The evaluation set keeps what it measured.
        status = StoryStatus.REJECTED if kind == VerdictKind.ERROR else StoryStatus.VERIFIED
        connection.execute(
            "UPDATE stories SET status = ? WHERE place_id = ? AND lang = ?",
            [status, story.place_id, story.lang],
        )
    return verdict


def dump_line(item: Model) -> str:
    return json.dumps(item.model_dump(mode="json"), ensure_ascii=False, sort_keys=True) + "\n"


def read_scope(connection: duckdb.DuckDBPyConnection, run_id: str) -> str:
    row = connection.execute("SELECT district FROM runs WHERE id = ?", [run_id]).fetchone()
    assert row is not None
    return row[0] or EVALUATION


def refuse_open_run(connection: duckdb.DuckDBPyConnection, district: str | None) -> None:
    """A sample is drawn among the stories of a finished run, which no longer change."""
    if run := open_run(connection, district):
        raise ReviewError(f"the run {run.id} is not complete: finish it first")


# Sample


def read_seed(connection: duckdb.DuckDBPyConnection, scope: str, language: Language) -> int | None:
    row = connection.execute(
        "SELECT seed FROM review_seeds WHERE district = ? AND lang = ?", [scope, language]
    ).fetchone()
    return int(row[0]) if row else None


def choose_seed(
    connection: duckdb.DuckDBPyConnection, scope: str, language: Language, seed: int | None
) -> int:
    """The seed asked for, or that of the review already started, or a new one."""
    chosen = seed or read_seed(connection, scope, language) or random.randrange(1, 1_000_000)
    connection.execute(
        "INSERT OR REPLACE INTO review_seeds VALUES (?, ?, ?)", [scope, language, chosen]
    )
    return chosen


def draw_sample(stories: Iterable[Story], seed: int, size: int) -> list[Story]:
    """A random sample that stays the same when one of its stories is written again."""

    def rank(story: Story) -> str:
        return hashlib.sha256(f"{seed}:{story.key}".encode()).hexdigest()

    return sorted(stories, key=rank)[:size]


# Publication gate


def find_gate_problems(
    connection: duckdb.DuckDBPyConnection, district: str, reviewed: Reviewed
) -> list[str]:
    """What forbids the publication of the district, whatever its places."""
    problems = []
    for language in Language:
        stories = [story for story in reviewed.stories if story.lang == language]
        seed = read_seed(connection, district, language)
        if seed is None:
            problems.append(f"no {language} sample was drawn for review")
            continue
        left = [
            story
            for story in draw_sample(stories, seed, config.REVIEW_SAMPLE_SIZE)
            if story.key not in reviewed.verdicts
        ]
        if left:
            problems.append(f"{len(left)} stories of the {language} sample have no verdict")
    faulty, read = count_faulty_sentences(connection, district)
    if read and faulty / read > config.MAXIMUM_FAULTY_RATE:
        problems.append(
            f"{faulty} of the {read} sentences reviewed are faulty "
            f"({faulty / read:.1%}, {config.MAXIMUM_FAULTY_RATE:.0%} at most)"
        )
    return problems


def count_faulty_sentences(connection: duckdb.DuckDBPyConnection, district: str) -> tuple[int, int]:
    """Faulty and reviewed sentences, teasers included, for the current prompt version.

    Stories rejected and written again since still count: the rate measures what was written.
    """
    rows = connection.execute(
        "SELECT run_id, place_id, lang, json_array_length(output, '$.sentences') "
        "FROM attempts JOIN runs ON runs.id = run_id "
        "WHERE district = ? AND status = 'verified' AND prompt_version = ?",
        [district, config.WRITER_PROMPT],
    ).fetchall()
    lengths = {
        (run_id, f"{place_id}--{language}"): count + 1 for run_id, place_id, language, count in rows
    }
    verdicts = read_verdicts(run_id for run_id, _ in lengths)
    counted = [(verdicts[key], length) for key, length in lengths.items() if key in verdicts]
    return (
        sum(len(verdict.sentences) for verdict, _ in counted),
        sum(length for _, length in counted),
    )


# What the maintainer reads


def write_review(
    path: Path,
    title: str,
    stories: Sequence[Story],
    reviewed: Reviewed,
    facts: Mapping[str, Sequence[Fact]],
) -> None:
    parts = [f"# {title}\n"]
    for number, story in enumerate(stories, start=1):
        place = reviewed.places[story.place_id]
        texts = {fact.id: fact.text for fact in facts[story.place_id]}
        memorial = ", memorial" if reviewed.memorial(place.id) else ""
        parts.append(
            f"## {number}. {place.name}\n\n`{story.key}` ({place.kind}{memorial})"
            f"{f', {place.address}' if place.address else ''}\n\n"
            f"**teaser** {story.teaser}\n"
        )
        for index, sentence in enumerate(story.sentences):
            cited = "\n".join(f"   - {texts[identifier]}" for identifier in sentence.fact_ids)
            parts.append(f"**{index}** {sentence.text}\n\n{cited}\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")


def prepare_sample(
    connection: duckdb.DuckDBPyConnection,
    district: str | None,
    language: Language,
    size: int,
    seed: int | None,
) -> tuple[Path, int]:
    """Write the stories of the sample that have no verdict yet."""
    refuse_open_run(connection, district)
    scope = district or EVALUATION
    reviewed = read_reviewed(connection, district)
    stories = [story for story in reviewed.stories if story.lang == language]
    chosen = choose_seed(connection, scope, language, seed)
    left = [
        story for story in draw_sample(stories, chosen, size) if story.key not in reviewed.verdicts
    ]
    path = config.REVIEWS_DIRECTORY / f"{scope}-{language}.md"
    title = f"{scope}, {language}: {len(left)} stories to review (seed {chosen})"
    write_review(path, title, left, reviewed, read_facts(connection, reviewed.places))
    return path, len(left)


def prepare_memorial(connection: duckdb.DuckDBPyConnection, district: str) -> tuple[Path, int]:
    """Write every story of a memorial place that has no verdict yet."""
    refuse_open_run(connection, district)
    reviewed = read_reviewed(connection, district)
    left = [
        story
        for story in reviewed.stories
        if reviewed.memorial(story.place_id) and story.key not in reviewed.verdicts
    ]
    path = config.REVIEWS_DIRECTORY / f"{district}-memorial.md"
    title = f"{district}, memorial places: {len(left)} stories to review"
    write_review(path, title, left, reviewed, read_facts(connection, reviewed.places))
    return path, len(left)
