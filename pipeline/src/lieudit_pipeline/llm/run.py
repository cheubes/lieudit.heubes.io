"""A data run: the stories of one district, moved forward one step at a time.

Each step reads the state on disk and in the work database, collects what the agents wrote, and
prepares what is left. Nothing is kept in memory between two steps, so that a run stopped at any
point goes on with the same command.
"""

import json
import logging
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import duckdb
from pydantic import ValidationError

from lieudit_pipeline import config
from lieudit_pipeline.db import read_eligible_places, read_facts
from lieudit_pipeline.llm.files import Batch, pending_batches, write_batches
from lieudit_pipeline.llm.prompts import writer_instructions
from lieudit_pipeline.llm.writer import WriterOutput, data_block, input_hash
from lieudit_pipeline.models import Language, StoryStatus

logger = logging.getLogger(__name__)

# A story with one of these statuses is left alone as long as what it was written from is the same.
SETTLED = (StoryStatus.VERIFIED, StoryStatus.UNWRITTEN)


@dataclass(frozen=True)
class StoryInput:
    """What the story of one place in one language is written from."""

    place_id: str
    language: Language
    data: Mapping[str, object]

    @property
    def key(self) -> str:
        return f"{self.place_id}--{self.language}"

    @property
    def hash(self) -> str:
        return input_hash(self.data, self.language)


@dataclass(frozen=True)
class Run:
    id: str
    district: str
    keys: tuple[str, ...]

    @property
    def directory(self) -> Path:
        return config.RUNS_DIRECTORY / self.id


@dataclass(frozen=True)
class Progress:
    """Where a run stands after a step."""

    stories: int
    written: int
    waiting: tuple[Batch, ...]


def stale_inputs(
    connection: duckdb.DuckDBPyConnection, district: str, languages: Sequence[Language]
) -> list[StoryInput]:
    """The stories of the district to write: new ones, and those whose input changed."""
    settled = {
        (place_id, language): hash_
        for place_id, language, hash_ in connection.execute(
            "SELECT place_id, lang, input_hash FROM stories WHERE list_contains(?, status)",
            [list(SETTLED)],
        ).fetchall()
    }
    return [
        story
        for story in current_inputs(connection, district, languages)
        if settled.get((story.place_id, story.language)) != story.hash
    ]


def current_inputs(
    connection: duckdb.DuckDBPyConnection, district: str, languages: Sequence[Language]
) -> list[StoryInput]:
    places = read_eligible_places(connection, district)
    facts = read_facts(connection, [place.id for place in places])
    return [
        StoryInput(place.id, language, data_block(place, facts[place.id]))
        for place in places
        for language in languages
    ]


def limit_places(stories: Iterable[StoryInput], limit: int | None) -> list[StoryInput]:
    stories = list(stories)
    kept = list(dict.fromkeys(story.place_id for story in stories))[:limit]
    return [story for story in stories if story.place_id in kept]


def open_run(connection: duckdb.DuckDBPyConnection, district: str) -> Run | None:
    row = connection.execute(
        "SELECT id, district, keys FROM runs WHERE district = ? AND closed_at IS NULL", [district]
    ).fetchone()
    return Run(row[0], row[1], tuple(row[2])) if row else None


def start_run(
    connection: duckdb.DuckDBPyConnection, district: str, stories: Sequence[StoryInput]
) -> Run:
    now = datetime.now(UTC)
    run = Run(
        id=f"{district}-{now:%Y%m%dT%H%M%S}",
        district=district,
        keys=tuple(story.key for story in stories),
    )
    connection.execute(
        "INSERT INTO runs VALUES (?, ?, ?, ?, NULL)",
        [run.id, district, list(run.keys), timestamp(now)],
    )
    return run


def advance(connection: duckdb.DuckDBPyConnection, run: Run) -> Progress:
    """Collect what the agents wrote, then prepare the batches of what is left."""
    inputs = run_inputs(connection, run)
    for batch in pending_batches(run.directory):
        if batch.output.exists():
            collect(connection, run, batch, inputs)

    written = written_keys(connection, run, inputs)
    waiting = pending_batches(run.directory)
    assigned = {key for batch in waiting for key in batch.read_items()}
    for language in Language:
        missing = [
            {"key": story.key, "data": story.data}
            for story in inputs.values()
            if story.language == language and story.key not in written | assigned
        ]
        write_batches(run.directory, "w", 1, language, missing, config.STORIES_PER_BATCH)
    return Progress(len(inputs), len(written), tuple(pending_batches(run.directory)))


def run_inputs(connection: duckdb.DuckDBPyConnection, run: Run) -> dict[str, StoryInput]:
    """The stories of the run, from the current facts, without the places no longer eligible."""
    return {
        story.key: story
        for story in current_inputs(connection, run.district, list(Language))
        if story.key in run.keys
    }


def remaining_stories(connection: duckdb.DuckDBPyConnection, run: Run) -> int:
    inputs = run_inputs(connection, run)
    return len(inputs) - len(written_keys(connection, run, inputs))


def collect(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    batch: Batch,
    inputs: Mapping[str, StoryInput],
) -> None:
    rows = batch.read_output()
    if rows is None:
        logger.warning("%s: unreadable output, the batch goes to a new agent", batch.name)
        batch.set_aside_output()
        return

    for key, item in batch.read_items().items():
        if key not in rows:
            logger.warning("%s: no story for %s", batch.name, key)
            continue
        story = inputs.get(key)
        if story is None or input_hash(item["data"], story.language) != story.hash:
            logger.warning("%s: the facts of %s changed, its story is ignored", batch.name, key)
            continue
        record_attempt(connection, run, batch, story, rows[key])
    for key in rows.keys() - batch.read_items().keys():
        logger.warning("%s: %s was not asked for", batch.name, key)
    batch.archive()


def record_attempt(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    batch: Batch,
    story: StoryInput,
    row: object,
) -> None:
    """Keep the attempt. Collecting the same file again replaces it: nothing counts twice."""
    failures = schema_failures(row)
    connection.execute(
        "INSERT OR REPLACE INTO attempts VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?)",
        [
            run.id,
            story.place_id,
            story.language,
            batch.attempt,
            story.hash,
            json.dumps(row, ensure_ascii=False),
            failures,
            StoryStatus.REJECTED if failures else None,
            config.WRITER_MODEL,
            config.WRITER_PROMPT,
            timestamp(datetime.now(UTC)),
        ],
    )


def schema_failures(row: object) -> list[str]:
    try:
        WriterOutput.model_validate_json(json.dumps(row), strict=True)
    except ValidationError as error:
        return [
            f"schema: {'.'.join(map(str, problem['loc']))}: {problem['msg']}"
            for problem in error.errors()
        ]
    return []


def written_keys(
    connection: duckdb.DuckDBPyConnection, run: Run, inputs: Mapping[str, StoryInput]
) -> set[str]:
    """The stories of the run that have an attempt made from their current facts."""
    rows = connection.execute(
        "SELECT place_id, lang, input_hash FROM attempts WHERE run_id = ?", [run.id]
    ).fetchall()
    hashes = {(f"{place_id}--{language}", hash_) for place_id, language, hash_ in rows}
    return {key for key, story in inputs.items() if (key, story.hash) in hashes}


def describe_batch(batch: Batch) -> str:
    return "\n".join(
        [
            f"story-writer {batch.name}",
            f"  Instructions: {writer_instructions(batch.language)}",
            f"  Input: {batch.input}",
            f"  Output: {batch.output}",
        ]
    )


def timestamp(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")
