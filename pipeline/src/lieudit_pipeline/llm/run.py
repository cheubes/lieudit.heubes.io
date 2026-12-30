"""A data run: the stories of one district, moved forward one step at a time.

Each step reads the state on disk and in the work database, collects what the agents wrote, and
prepares what is left. Nothing is kept in memory between two steps, so that a run stopped at any
point goes on with the same command.
"""

import hashlib
import json
import logging
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import duckdb
from pydantic import ValidationError

from lieudit_pipeline import config
from lieudit_pipeline.db import read_eligible_places, read_facts, read_stories
from lieudit_pipeline.llm.checks import check_story
from lieudit_pipeline.llm.files import (
    MEMORIAL_VERIFICATION,
    VERIFICATION,
    WRITING,
    Batch,
    pending_batches,
    write_batches,
)
from lieudit_pipeline.llm.prompts import (
    memorial_verifier_instructions,
    verifier_instructions,
    writer_instructions,
)
from lieudit_pipeline.llm.verifier import (
    Judgment,
    doubts,
    memorial_item,
    read_judgments,
    read_memorial_judgments,
    rejection_reasons,
    verification_item,
)
from lieudit_pipeline.llm.writer import WriterOutput, data_block, input_hash
from lieudit_pipeline.models import Language, Story, StoryStatus

logger = logging.getLogger(__name__)

# A story with one of these statuses is left alone as long as what it was written from is the same.
SETTLED = (StoryStatus.VERIFIED, StoryStatus.NEEDS_REVIEW, StoryStatus.UNWRITTEN)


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

    @property
    def memorial(self) -> bool:
        """Memorial before its writing: the memorial verifier judges its tone (ADR-0069)."""
        return bool(self.data.get("memorial"))


@dataclass(frozen=True)
class Control:
    """A story with a planted error, given to a verifier among the others: the memorial verifier
    for a breach of tone."""

    key: str
    language: Language
    data: Mapping[str, object]
    output: WriterOutput
    memorial: bool = False

    @property
    def stage(self) -> str:
        return MEMORIAL_VERIFICATION if self.memorial else VERIFICATION


@dataclass(frozen=True)
class Run:
    id: str
    # None for the evaluation set, which has its own database.
    district: str | None
    keys: tuple[str, ...]

    @property
    def directory(self) -> Path:
        return config.RUNS_DIRECTORY / self.id


@dataclass(frozen=True)
class Attempt:
    """The last attempt of a story, made from its current facts."""

    number: int
    row: object
    failures: tuple[str, ...]
    status: StoryStatus | None
    # Those of the fact verifier, once it has judged.
    judgments: tuple[Judgment, ...] | None = None

    @property
    def output(self) -> WriterOutput:
        return WriterOutput.model_validate_json(json.dumps(self.row), strict=True)


@dataclass(frozen=True)
class Progress:
    """Where a run stands after a step."""

    stories: int
    verified: int
    needs_review: int
    unwritten: int
    waiting: tuple[Batch, ...]


def stale_inputs(
    connection: duckdb.DuckDBPyConnection,
    district: str | None,
    languages: Sequence[Language],
    unwritten: bool = False,
) -> list[StoryInput]:
    """The stories of the district to write: new ones, those whose input changed, those that
    fail a check added since they were verified, and with `unwritten`, those rejected three
    times (ADR-0072)."""
    statuses = [status for status in SETTLED if not unwritten or status != StoryStatus.UNWRITTEN]
    rows = connection.execute(
        "SELECT place_id, lang, stories.input_hash, stories.status, attempts.output "
        "FROM stories LEFT JOIN attempts USING (place_id, lang, run_id, attempt) "
        "WHERE list_contains(?, stories.status)",
        [statuses],
    ).fetchall()
    settled = {(place_id, language): hash_ for place_id, language, hash_, _, _ in rows}
    outputs = {
        (place_id, language): json.loads(output)
        for place_id, language, _, status, output in rows
        if status == StoryStatus.VERIFIED and output is not None
    }
    return [
        story
        for story in current_inputs(connection, district, languages)
        if settled.get((story.place_id, story.language)) != story.hash
        or (
            (output := outputs.get((story.place_id, story.language))) is not None
            and find_failures(story, output)
        )
    ]


def current_stories(
    connection: duckdb.DuckDBPyConnection,
    district: str | None,
    statuses: Sequence[StoryStatus] = (StoryStatus.VERIFIED,),
) -> list[Story]:
    """The verified stories of the district that were written from its current facts."""
    inputs = {
        story.key: story.hash for story in current_inputs(connection, district, list(Language))
    }
    place_ids = {key.split("--")[0] for key in inputs}
    return [
        story
        for story in read_stories(connection, place_ids)
        if inputs.get(story.key) == story.input_hash and story.status in statuses
    ]


def current_inputs(
    connection: duckdb.DuckDBPyConnection, district: str | None, languages: Sequence[Language]
) -> list[StoryInput]:
    places = read_eligible_places(connection, district)
    facts = read_facts(connection, [place.id for place in places])
    return [
        StoryInput(place.id, language, data_block(place, facts[place.id]))
        for place in places
        for language in languages
    ]


def limit_places(stories: Iterable[StoryInput], limit: int | None) -> list[StoryInput]:
    """The stories of `limit` places, drawn in a stable order that mixes the kinds (ADR-0046)."""
    stories = list(stories)
    place_ids = sorted(
        dict.fromkeys(story.place_id for story in stories),
        key=lambda place_id: hashlib.sha256(place_id.encode()).digest(),
    )
    kept = set(place_ids[:limit])
    return [story for story in stories if story.place_id in kept]


def open_run(connection: duckdb.DuckDBPyConnection, district: str | None) -> Run | None:
    row = connection.execute(
        "SELECT id, district, keys FROM runs "
        "WHERE district IS NOT DISTINCT FROM ? AND closed_at IS NULL",
        [district],
    ).fetchone()
    return Run(row[0], row[1], tuple(row[2])) if row else None


def start_run(
    connection: duckdb.DuckDBPyConnection, district: str | None, stories: Sequence[StoryInput]
) -> Run:
    now = datetime.now(UTC)
    run = Run(
        id=f"{district or 'eval'}-{now:%Y%m%dT%H%M%S}",
        district=district,
        keys=tuple(story.key for story in stories),
    )
    connection.execute(
        "INSERT INTO runs VALUES (?, ?, ?, ?, NULL)",
        [run.id, district, list(run.keys), timestamp(now)],
    )
    return run


def advance(
    connection: duckdb.DuckDBPyConnection, run: Run, controls: Sequence[Control] = ()
) -> Progress:
    """Collect what the agents wrote, then prepare the batches of what is left."""
    controls_by_key = {control.key: control for control in controls}
    inputs = run_inputs(connection, run)
    for batch in pending_batches(run.directory):
        if batch.output.exists():
            collect(connection, run, batch, inputs, controls_by_key)

    attempts = last_attempts(connection, run, inputs)
    settled = settle_stories(connection, run, inputs, attempts)
    judged = judged_controls(connection, run)
    prepare(
        run,
        {key: story for key, story in inputs.items() if key not in settled},
        attempts,
        [control for control in controls if control.key not in judged],
    )
    waiting = tuple(pending_batches(run.directory))
    if not waiting:
        connection.execute(
            "UPDATE runs SET closed_at = ? WHERE id = ?", [timestamp(datetime.now(UTC)), run.id]
        )
    counts = Counter(settled.values())
    return Progress(
        stories=len(inputs),
        verified=counts[StoryStatus.VERIFIED],
        needs_review=counts[StoryStatus.NEEDS_REVIEW],
        unwritten=counts[StoryStatus.UNWRITTEN],
        waiting=waiting,
    )


def run_inputs(connection: duckdb.DuckDBPyConnection, run: Run) -> dict[str, StoryInput]:
    """The stories of the run, from the current facts, without the places no longer eligible."""
    return {
        story.key: story
        for story in current_inputs(connection, run.district, list(Language))
        if story.key in run.keys
    }


def remaining_stories(connection: duckdb.DuckDBPyConnection, run: Run) -> int:
    inputs = run_inputs(connection, run)
    return len(inputs) - len(final_statuses(last_attempts(connection, run, inputs)))


# Collecting


def collect(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    batch: Batch,
    inputs: Mapping[str, StoryInput],
    controls: Mapping[str, Control],
) -> None:
    rows = batch.read_output()
    if rows is None:
        logger.warning("%s: unreadable output, the batch goes to a new agent", batch.name)
        batch.set_aside_output()
        return

    items = batch.read_items()
    attempts = last_attempts(connection, run, inputs)
    for key, item in items.items():
        if key not in rows:
            logger.warning("%s: nothing for %s", batch.name, key)
        elif key in controls:
            collect_control(connection, run, batch, controls[key], rows[key])
        elif key not in inputs:
            logger.warning("%s: %s left the run", batch.name, key)
        elif batch.stage == WRITING:
            collect_story(connection, run, batch, inputs[key], item["data"], rows[key])
        elif batch.stage == VERIFICATION:
            collect_judgments(connection, run, batch, inputs[key], attempts.get(key), rows[key])
        else:
            collect_memorial_judgments(
                connection, run, batch, inputs[key], attempts.get(key), rows[key]
            )
    for key in rows.keys() - items.keys():
        logger.warning("%s: %s was not asked for", batch.name, key)
    batch.archive()


def collect_story(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    batch: Batch,
    story: StoryInput,
    written_from: object,
    row: object,
) -> None:
    """Check a story and keep the attempt. Collecting the same file again replaces it."""
    if input_hash(written_from, story.language) != story.hash:
        logger.warning("%s: the facts of %s changed, its story is ignored", batch.name, story.key)
        return
    failures = find_failures(story, row)
    connection.execute(
        "INSERT OR REPLACE INTO attempts "
        "VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, NULL, NULL, ?, NULL, NULL)",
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


def find_failures(story: StoryInput, row: object) -> list[str]:
    try:
        output = WriterOutput.model_validate_json(json.dumps(row), strict=True)
    except ValidationError as error:
        return [
            f"schema: {'.'.join(map(str, problem['loc']))}: {problem['msg']}"
            for problem in error.errors()
        ]
    return check_story(output, story.data, story.language).failures


def collect_judgments(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    batch: Batch,
    story: StoryInput,
    attempt: Attempt | None,
    row: object,
) -> None:
    if (
        attempt is None
        or attempt.number != batch.attempt
        or attempt.status is not None
        or attempt.judgments is not None
    ):
        logger.warning("%s: %s is no longer to verify", batch.name, story.key)
        return
    judgments = read_judgments(json.dumps(row), attempt.output)
    if judgments is None:
        # The fault of the verifier, not of the writer: it costs no attempt.
        logger.warning("%s: incomplete judgments for %s", batch.name, story.key)
        return
    reasons = rejection_reasons(judgments)
    if reasons:
        status: StoryStatus | None = StoryStatus.REJECTED
    elif story.memorial and config.MEMORIAL_VERIFIER_PROMPT:
        # Its tone is judged next, whatever the doubts on its facts.
        status = None
    else:
        status = StoryStatus.NEEDS_REVIEW if doubts(judgments) else StoryStatus.VERIFIED
    connection.execute(
        "UPDATE attempts SET judgments = ?, failures = ?, status = ?, verifier_model = ?, "
        "verifier_prompt = ? WHERE run_id = ? AND place_id = ? AND lang = ? AND attempt = ?",
        [
            json.dumps([judgment.model_dump() for judgment in judgments], ensure_ascii=False),
            reasons,
            status,
            config.VERIFIER_MODEL,
            config.VERIFIER_PROMPT,
            run.id,
            story.place_id,
            story.language,
            attempt.number,
        ],
    )


def collect_memorial_judgments(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    batch: Batch,
    story: StoryInput,
    attempt: Attempt | None,
    row: object,
) -> None:
    if (
        attempt is None
        or attempt.number != batch.attempt
        or attempt.status is not None
        or attempt.judgments is None
    ):
        logger.warning("%s: %s is no longer to verify", batch.name, story.key)
        return
    judgments = read_memorial_judgments(json.dumps(row), attempt.output)
    if judgments is None:
        logger.warning("%s: incomplete judgments for %s", batch.name, story.key)
        return
    reasons = rejection_reasons(judgments)
    if reasons:
        status = StoryStatus.REJECTED
    elif doubts(attempt.judgments) or doubts(judgments):
        status = StoryStatus.NEEDS_REVIEW
    else:
        status = StoryStatus.VERIFIED
    connection.execute(
        "UPDATE attempts SET memorial_judgments = ?, failures = ?, status = ?, "
        "memorial_verifier_prompt = ? "
        "WHERE run_id = ? AND place_id = ? AND lang = ? AND attempt = ?",
        [
            json.dumps([judgment.model_dump() for judgment in judgments], ensure_ascii=False),
            reasons,
            status,
            config.MEMORIAL_VERIFIER_PROMPT,
            run.id,
            story.place_id,
            story.language,
            attempt.number,
        ],
    )


def collect_control(
    connection: duckdb.DuckDBPyConnection, run: Run, batch: Batch, control: Control, row: object
) -> None:
    read = read_memorial_judgments if control.memorial else read_judgments
    judgments = read(json.dumps(row), control.output)
    if judgments is None:
        logger.warning("%s: incomplete judgments for %s", batch.name, control.key)
        return
    connection.execute(
        "INSERT OR REPLACE INTO control_judgments VALUES (?, ?, ?)",
        [
            run.id,
            control.key,
            json.dumps([judgment.model_dump() for judgment in judgments], ensure_ascii=False),
        ],
    )


def judged_controls(connection: duckdb.DuckDBPyConnection, run: Run) -> set[str]:
    rows = connection.execute(
        "SELECT key FROM control_judgments WHERE run_id = ?", [run.id]
    ).fetchall()
    return {key for (key,) in rows}


# Deciding


def last_attempts(
    connection: duckdb.DuckDBPyConnection, run: Run, inputs: Mapping[str, StoryInput]
) -> dict[str, Attempt]:
    """The last attempt of each story, leaving out those made from facts that changed since."""
    rows = connection.execute(
        "SELECT place_id, lang, input_hash, attempt, output, failures, status, judgments "
        "FROM attempts WHERE run_id = ? ORDER BY attempt",
        [run.id],
    ).fetchall()
    attempts = {}
    for place_id, language, hash_, number, output, failures, status, judgments in rows:
        key = f"{place_id}--{language}"
        if key in inputs and inputs[key].hash == hash_:
            attempts[key] = Attempt(
                number=number,
                row=json.loads(output),
                failures=tuple(failures),
                status=StoryStatus(status) if status else None,
                judgments=(
                    tuple(
                        Judgment.model_validate_json(json.dumps(item))
                        for item in json.loads(judgments)
                    )
                    if judgments
                    else None
                ),
            )
    return attempts


def final_statuses(attempts: Mapping[str, Attempt]) -> dict[str, StoryStatus]:
    """The stories that need nothing more from the agents: verified, doubted, or rejected for the
    last time."""
    statuses: dict[str, StoryStatus] = {}
    for key, attempt in attempts.items():
        if attempt.status in (StoryStatus.VERIFIED, StoryStatus.NEEDS_REVIEW):
            statuses[key] = attempt.status
        elif attempt.status == StoryStatus.REJECTED and attempt.number >= config.MAXIMUM_ATTEMPTS:
            statuses[key] = StoryStatus.UNWRITTEN
    return statuses


def settle_stories(
    connection: duckdb.DuckDBPyConnection,
    run: Run,
    inputs: Mapping[str, StoryInput],
    attempts: Mapping[str, Attempt],
) -> dict[str, StoryStatus]:
    statuses = final_statuses(attempts)
    for key, status in statuses.items():
        story = inputs[key]
        connection.execute(
            "INSERT OR REPLACE INTO stories VALUES (?, ?, ?, ?, ?, ?)",
            [
                story.place_id,
                story.language,
                status,
                story.hash,
                run.id,
                attempts[key].number,
            ],
        )
    return statuses


# Preparing


def prepare(
    run: Run,
    inputs: Mapping[str, StoryInput],
    attempts: Mapping[str, Attempt],
    controls: Sequence[Control],
) -> None:
    """Write the batches of the stories that no waiting batch holds."""
    waiting = {
        (batch.stage, key) for batch in pending_batches(run.directory) for key in batch.read_items()
    }
    batches: defaultdict[tuple[str, int, Language], list[dict[str, object]]] = defaultdict(list)
    for key, story in inputs.items():
        attempt = attempts.get(key)
        if attempt is not None and attempt.status is None and attempt.judgments is not None:
            stage, number = MEMORIAL_VERIFICATION, attempt.number
            item = memorial_item(key, attempt.output, story.data)
        elif attempt is not None and attempt.status is None:
            stage, number = VERIFICATION, attempt.number
            names = check_story(attempt.output, story.data, story.language).names_to_check
            item = verification_item(key, attempt.output, story.data, names)
        else:
            stage, number = WRITING, attempt.number + 1 if attempt else 1
            item = {"key": key, "data": story.data}
            if attempt:
                item |= {"rejected": attempt.row, "reasons": list(attempt.failures)}
        if (stage, key) not in waiting:
            batches[stage, number, story.language].append(item)
    left = [control for control in controls if (control.stage, control.key) not in waiting]
    add_controls(batches, left, alone=not waiting and not batches)
    for (stage, number, language), items in batches.items():
        write_batches(run.directory, stage, number, language, items, config.STORIES_PER_BATCH)


def add_controls(
    batches: dict[tuple[str, int, Language], list[dict[str, object]]],
    controls: Sequence[Control],
    *,
    alone: bool,
) -> None:
    """Mix the controls with the stories to verify, in an order that says nothing of them."""
    for stage in (VERIFICATION, MEMORIAL_VERIFICATION):
        for language in Language:
            items = [
                control_item(control, language)
                for control in controls
                if control.language == language and control.stage == stage
            ]
            stories = batches.get((stage, 1, language), [])
            # Alone in a batch, they would be easy to recognize: they wait for stories to verify,
            # unless none is left.
            if items and (stories or alone):
                batches[stage, 1, language] = sorted(
                    stories + items,
                    key=lambda item: hashlib.sha256(str(item["key"]).encode()).digest(),
                )


def control_item(control: Control, language: Language) -> dict[str, object]:
    if control.memorial:
        return memorial_item(control.key, control.output, control.data)
    names = check_story(control.output, control.data, language).names_to_check
    return verification_item(control.key, control.output, control.data, names)


def describe_batch(batch: Batch) -> str:
    if batch.stage == WRITING:
        agent, instructions = "story-writer", writer_instructions(batch.language, batch.attempt)
    elif batch.stage == VERIFICATION:
        agent, instructions = "story-verifier", verifier_instructions()
    else:
        agent, instructions = "story-verifier", memorial_verifier_instructions()
    return "\n".join(
        [
            f"{agent} {batch.name}",
            *(f"  Instructions: {path}" for path in instructions),
            f"  Input: {batch.input}",
            f"  Output: {batch.output}",
        ]
    )


def timestamp(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")
