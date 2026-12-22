"""The evaluation of a prompt or model version on a fixed set of places (ADR-0024).

Each version has its own work database, filled with the frozen places, and goes through the same
run as a district. Its result is kept in data/eval/results/, so that the next one compares to it.
"""

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path

import duckdb

from lieudit_pipeline import config
from lieudit_pipeline.build.places import BuildResult
from lieudit_pipeline.build.text import fold
from lieudit_pipeline.db import save_build
from lieudit_pipeline.llm.prompts import prompt_path
from lieudit_pipeline.llm.run import Control, current_stories
from lieudit_pipeline.llm.verifier import PASSED, Judgment, MemorialJudgment
from lieudit_pipeline.llm.writer import WriterOutput
from lieudit_pipeline.models import Fact, Language, Model, Place, Story, StoryStatus
from lieudit_pipeline.review import Reviewed, read_reviewed
from lieudit_pipeline.stats import count_stages, describe_rate, read_run_ids


class EvaluationError(ValueError):
    """The evaluation cannot run."""


class EvaluationPlace(Model):
    """A place of the set, with its facts as they were when it was chosen."""

    place: Place
    facts: tuple[Fact, ...]


class Annotation(Model):
    """What a good story of one place uses and avoids, in both languages."""

    place_id: str
    # The facts that a good story uses.
    must_use: tuple[str, ...]
    # Words that a story must not hold, such as a year where the facts only give a century.
    traps: tuple[str, ...]
    note: str


class PlantedError(Model):
    """A story with one sentence changed, so that its facts no longer support it, or, for the
    memorial verifier, so that it breaks a memorial rule (ADR-0069)."""

    key: str
    lang: Language
    error: str
    index: int
    data: dict[str, object]
    story: WriterOutput
    memorial: bool = False

    @property
    def control(self) -> Control:
        return Control(self.key, self.lang, self.data, self.story, self.memorial)


class StoryResult(Model):
    status: StoryStatus
    missing_facts: tuple[str, ...] = ()
    traps: tuple[str, ...] = ()


class EvaluationResult(Model):
    version: str
    finished_at: str
    stories: int
    verified: int
    unwritten: int
    checked: int
    rejected_by_checks: int
    judged: int
    rejected_by_verifier: int
    annotated_stories: int
    must_use_facts: int
    controls: int
    controls_missed: tuple[str, ...]
    reviewed: int
    # Measured since ADR-0068 and ADR-0069: absent from the results made before.
    needs_review: int = 0
    doubted_by_verifier: int = 0
    memorial_judged: int = 0
    rejected_by_memorial_verifier: int = 0
    doubted_by_memorial_verifier: int = 0
    memorial_controls: int = 0
    memorial_controls_missed: tuple[str, ...] = ()
    faulty: tuple[str, ...]
    interest: float | None
    results: dict[str, StoryResult]


# The version under evaluation


@contextmanager
def evaluated_version(
    writer: int | None, verifier: int | None, memorial_verifier: int | None = None
) -> Iterator[str]:
    """Point the configuration to a version of the prompts, and to its own database and reviews.
    A memorial verifier 0 measures a version without one."""
    if memorial_verifier is None:
        memorial_prompt = config.MEMORIAL_VERIFIER_PROMPT
    else:
        memorial_prompt = f"memorial-verifier-{memorial_verifier}" if memorial_verifier else None
    writer_prompt = f"writer-{writer}" if writer else config.WRITER_PROMPT
    verifier_prompt = f"verifier-{verifier}" if verifier else config.VERIFIER_PROMPT
    for name in (
        *(f"{writer_prompt}.{language}.md" for language in Language),
        f"{verifier_prompt}.md",
        *([f"{memorial_prompt}.md"] if memorial_prompt else []),
    ):
        if not prompt_path(name).exists():
            raise EvaluationError(f"no prompt {name}")
    version = describe_version(writer_prompt, verifier_prompt, memorial_prompt)
    changes = {
        "WRITER_PROMPT": writer_prompt,
        "VERIFIER_PROMPT": verifier_prompt,
        "MEMORIAL_VERIFIER_PROMPT": memorial_prompt,
        "DATABASE_PATH": config.EVALUATION_WORK_DIRECTORY / f"{version}.duckdb",
        "VERDICTS_DIRECTORY": config.EVALUATION_DIRECTORY / "reviews",
    }
    previous = {name: getattr(config, name) for name in changes}
    for name, value in changes.items():
        setattr(config, name, value)
    try:
        yield version
    finally:
        for name, value in previous.items():
            setattr(config, name, value)


def describe_version(writer: str, verifier: str, memorial_verifier: str | None = None) -> str:
    models = (config.WRITER_MODEL, config.VERIFIER_MODEL)
    writer_model, verifier_model = (model.removeprefix("claude-") for model in models)
    version = f"{writer}-{writer_model}--{verifier}-{verifier_model}"
    # The memorial verifier is the same model as the fact verifier.
    return f"{version}--{memorial_verifier}-{verifier_model}" if memorial_verifier else version


# The evaluation set


def load_places(connection: duckdb.DuckDBPyConnection) -> None:
    """Fill the work database of the version with the frozen places."""
    rows = read_rows(config.EVALUATION_DIRECTORY / "places.jsonl", EvaluationPlace)
    if not rows:
        raise EvaluationError("data/eval/places.jsonl is missing")
    places = [row.place for row in rows]
    facts = [fact for row in rows for fact in row.facts]
    # A mistake in the annotations is found before the run, not after.
    read_annotations({row.place.id: [fact.id for fact in row.facts] for row in rows})
    save_build(connection, [], BuildResult(places=places, facts=facts, dropped=[]))


def read_controls() -> list[PlantedError]:
    """The planted errors, without those of tone for a version without memorial verifier."""
    controls = read_rows(config.EVALUATION_DIRECTORY / "control.jsonl", PlantedError)
    return [
        control for control in controls if config.MEMORIAL_VERIFIER_PROMPT or not control.memorial
    ]


def read_annotations(places: Mapping[str, Sequence[str]]) -> dict[str, Annotation]:
    """The annotation of each place, whose facts are given to check the identifiers."""
    annotations = read_rows(config.EVALUATION_DIRECTORY / "annotations.jsonl", Annotation)
    for annotation in annotations:
        unknown = set(annotation.must_use) - set(places.get(annotation.place_id, ()))
        if unknown or annotation.place_id not in places:
            raise EvaluationError(
                f"annotations.jsonl: {annotation.place_id} is not in the set, "
                f"or has no fact {', '.join(sorted(unknown))}"
            )
    return {annotation.place_id: annotation for annotation in annotations}


def read_rows[Row: Model](path: Path, model: type[Row]) -> list[Row]:
    if not path.exists():
        return []
    return [model.model_validate_json(line) for line in path.read_text("utf-8").splitlines()]


# Result


def measure(connection: duckdb.DuckDBPyConnection, version: str) -> EvaluationResult:
    """The result of the version once its run is complete, with the verdicts given since."""
    [(finished_at,)] = connection.execute("SELECT max(closed_at) FROM runs").fetchall()
    facts: dict[str, list[str]] = {}
    for place_id, fact_id in connection.execute("SELECT place_id, id FROM facts").fetchall():
        facts.setdefault(place_id, []).append(fact_id)
    annotations = read_annotations(facts)
    reviewed = read_reviewed(connection, None)
    stories = {story.key: story for story in reviewed.stories}
    doubted = {
        story.key: story for story in current_stories(connection, None, [StoryStatus.NEEDS_REVIEW])
    }
    results = {
        key: judge_story(stories.get(key) or doubted.get(key), annotations.get(key.split("--")[0]))
        for key in (
            f"{place_id}--{language}" for place_id in sorted(facts) for language in Language
        )
    }
    faulty = [key for key, verdict in reviewed.verdicts.items() if verdict.sentences]
    annotated = [story for story in reviewed.stories if story.place_id in annotations]
    all_controls = read_controls()
    controls = [control for control in all_controls if not control.memorial]
    memorial_controls = [control for control in all_controls if control.memorial]
    missed = find_missed_controls(connection, all_controls)
    counts = count_stages(connection, read_run_ids(connection, None))
    return EvaluationResult(
        version=version,
        finished_at=finished_at,
        stories=len(results),
        verified=len(stories),
        unwritten=len(results) - len(stories) - len(doubted),
        checked=counts.checked,
        rejected_by_checks=counts.rejected_by_checks,
        judged=counts.verified,
        rejected_by_verifier=counts.rejected_by_verifier,
        annotated_stories=len(annotated),
        must_use_facts=sum(len(annotations[story.place_id].must_use) for story in annotated),
        controls=len(controls),
        controls_missed=tuple(key for key in missed if key in {c.key for c in controls}),
        reviewed=len(reviewed.verdicts),
        needs_review=len(doubted),
        doubted_by_verifier=counts.doubted_by_verifier,
        memorial_judged=counts.memorial_judged,
        rejected_by_memorial_verifier=counts.rejected_by_memorial_verifier,
        doubted_by_memorial_verifier=counts.doubted_by_memorial_verifier,
        memorial_controls=len(memorial_controls),
        memorial_controls_missed=tuple(
            key for key in missed if key in {c.key for c in memorial_controls}
        ),
        faulty=tuple(sorted(faulty)),
        interest=average_interest(reviewed),
        results=results,
    )


def judge_story(story: Story | None, annotation: Annotation | None) -> StoryResult:
    if story is None:
        return StoryResult(status=StoryStatus.UNWRITTEN)
    if annotation is None:
        return StoryResult(status=story.status)
    cited = {identifier for sentence in story.sentences for identifier in sentence.fact_ids}
    text = f" {fold(story.teaser)} {fold(story.body)} "
    return StoryResult(
        status=story.status,
        missing_facts=tuple(fact for fact in annotation.must_use if fact not in cited),
        traps=tuple(trap for trap in annotation.traps if f" {fold(trap)} " in text),
    )


def find_missed_controls(
    connection: duckdb.DuckDBPyConnection, controls: Sequence[PlantedError]
) -> list[str]:
    """The planted errors that their verifier let pass. A doubt finds the error: it goes to the
    maintainer."""
    rows = connection.execute(
        "SELECT key, judgments FROM control_judgments ORDER BY run_id"
    ).fetchall()
    memorial = {control.key for control in controls if control.memorial}
    verdicts = {}
    for key, judgments in rows:
        model = MemorialJudgment if key in memorial else Judgment
        for row in json.loads(judgments):
            judgment = model.model_validate_json(json.dumps(row))
            verdicts[key, judgment.index] = judgment.verdict
    return [
        control.key
        for control in controls
        if verdicts.get((control.key, control.index), PASSED[0]) in PASSED
    ]


def average_interest(reviewed: Reviewed) -> float | None:
    """Only the verdicts given before ADR-0068 have a score."""
    scores = [
        verdict.interest for verdict in reviewed.verdicts.values() if verdict.interest is not None
    ]
    return round(sum(scores) / len(scores), 2) if scores else None


# Report


def write_report(result: EvaluationResult) -> Path:
    """Keep the result, and compare it to the last one of another version."""
    directory = config.EVALUATION_DIRECTORY / "results"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{result.version}.json").write_text(
        result.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    results = [
        EvaluationResult.model_validate_json(path.read_text("utf-8"))
        for path in directory.glob("*.json")
    ]
    earlier = [
        other
        for other in results
        if other.version != result.version and other.finished_at <= result.finished_at
    ]
    previous = max(earlier, key=lambda other: other.finished_at, default=None)

    reports = config.EVALUATION_DIRECTORY / "reports"
    reports.mkdir(exist_ok=True)
    path = reports / f"{result.finished_at[:10]}-{result.version}.md"
    path.write_text(describe_result(result, previous), encoding="utf-8")
    return path


def describe_result(result: EvaluationResult, previous: EvaluationResult | None) -> str:
    versions = [previous, result] if previous else [result]
    measures = [describe_measures(version) for version in versions]
    lines = [
        f"# Evaluation of {result.version}",
        "",
        f"| | {' | '.join(version.version for version in versions)} |",
        f"|---|{'---|' * len(versions)}",
        *(
            f"| {name} | {' | '.join(values[name] for values in measures)} |"
            for name in measures[0]
        ),
        "",
        "## Details",
        "",
        *describe_list("Control errors missed", result.controls_missed),
        *describe_list("Control errors of tone missed", result.memorial_controls_missed),
        *describe_list("Accepted by the verifier, faulty in review", result.faulty),
        *describe_list(
            "Expected facts left out",
            [
                f"{key}: {', '.join(story.missing_facts)}"
                for key, story in result.results.items()
                if story.missing_facts
            ],
        ),
        *describe_list(
            "Traps",
            [
                f"{key}: {', '.join(story.traps)}"
                for key, story in result.results.items()
                if story.traps
            ],
        ),
    ]
    if previous:
        lines += describe_list(
            f"Changed since {previous.version}",
            [
                f"{key}: {describe_story(previous.results.get(key))}, then {describe_story(story)}"
                for key, story in result.results.items()
                if previous.results.get(key) != story
            ],
        )
    return "\n".join(lines).rstrip() + "\n"


def describe_measures(result: EvaluationResult) -> dict[str, str]:
    missing = sum(len(story.missing_facts) for story in result.results.values())
    trapped = sum(bool(story.traps) for story in result.results.values())
    return {
        "Stories verified": describe_rate(result.verified, result.stories),
        "Rejected by the checks": describe_rate(result.rejected_by_checks, result.checked),
        "Rejected by the verifier": describe_rate(result.rejected_by_verifier, result.judged),
        "Doubted by the verifier": describe_rate(result.doubted_by_verifier, result.judged),
        "Rejected by the memorial verifier": describe_rate(
            result.rejected_by_memorial_verifier, result.memorial_judged
        ),
        "Doubted by the memorial verifier": describe_rate(
            result.doubted_by_memorial_verifier, result.memorial_judged
        ),
        "Stories to review": describe_rate(result.needs_review, result.stories),
        "Expected facts used": describe_rate(
            result.must_use_facts - missing, result.must_use_facts
        ),
        "Stories with a trap": describe_rate(trapped, result.annotated_stories),
        "Control errors missed": describe_rate(len(result.controls_missed), result.controls),
        "Control errors of tone missed": describe_rate(
            len(result.memorial_controls_missed), result.memorial_controls
        ),
        "Faulty stories in review": describe_rate(len(result.faulty), result.reviewed),
        "Average interest": f"{result.interest:.1f}" if result.interest else "not scored",
    }


def describe_story(story: StoryResult | None) -> str:
    if story is None:
        return "absent"
    details = [f"without {', '.join(story.missing_facts)}"] if story.missing_facts else []
    details += [f"with {', '.join(story.traps)}"] if story.traps else []
    return " ".join([story.status, *details])


def describe_list(title: str, items: Sequence[str]) -> list[str]:
    return [f"**{title}**: {len(items)}", "", *(f"- {item}" for item in items), ""]
