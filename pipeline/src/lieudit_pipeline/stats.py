"""What the work database says of the runs: states, rejections and interest of the stories."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

import duckdb

from lieudit_pipeline.db import read_eligible_places
from lieudit_pipeline.llm.run import current_stories, open_run, remaining_stories
from lieudit_pipeline.models import Language, StoryStatus
from lieudit_pipeline.review import Reviewed, read_reviewed


@dataclass(frozen=True)
class StageCounts:
    """What each stage received and rejected, retries included."""

    checked: int
    rejected_by_checks: int
    verified: int
    rejected_by_verifier: int
    retries: int


def count_stages(
    connection: duckdb.DuckDBPyConnection, run_ids: Iterable[str], language: Language | None = None
) -> StageCounts:
    """Only a story that passed the checks has judgments."""
    row = connection.execute(
        "SELECT count(*), count(*) FILTER (status = 'rejected' AND judgments IS NULL), "
        "count(*) FILTER (judgments IS NOT NULL), "
        "count(*) FILTER (status = 'rejected' AND judgments IS NOT NULL), "
        "count(*) FILTER (attempt > 1) "
        "FROM attempts WHERE run_id IN (SELECT unnest(?::VARCHAR[])) "
        "AND (? IS NULL OR lang = ?)",
        [list(run_ids), language, language],
    ).fetchone()
    assert row is not None
    return StageCounts(*row)


def read_run_ids(connection: duckdb.DuckDBPyConnection, district: str | None) -> list[str]:
    rows = connection.execute(
        "SELECT id FROM runs WHERE district IS NOT DISTINCT FROM ? ORDER BY id", [district]
    ).fetchall()
    return [run_id for (run_id,) in rows]


def describe_rate(part: int, whole: int) -> str:
    return f"{part} of {whole} ({part / whole:.0%})" if whole else "none"


def describe_stages(counts: StageCounts) -> str:
    return (
        f"rejected by the checks: {describe_rate(counts.rejected_by_checks, counts.checked)}, "
        f"by the verifier: {describe_rate(counts.rejected_by_verifier, counts.verified)}, "
        f"{counts.retries} retries"
    )


def describe_stories(connection: duckdb.DuckDBPyConnection) -> str:
    """The state of each district that has a run."""
    rows = connection.execute("SELECT DISTINCT district FROM runs ORDER BY district").fetchall()
    if not rows:
        return "No story yet."
    return "\n\n".join(describe_district(connection, district) for (district,) in rows)


def describe_district(connection: duckdb.DuckDBPyConnection, district: str) -> str:
    places = read_eligible_places(connection, district)
    reviewed = read_reviewed(connection, district)
    unwritten = connection.execute(
        "SELECT lang, count(*) FROM stories JOIN places ON places.id = place_id "
        "WHERE status = ? AND district = ? GROUP BY lang",
        [StoryStatus.UNWRITTEN, district],
    ).fetchall()
    unwritten_by_language = dict(unwritten)
    rejected = current_stories(connection, district, [StoryStatus.REJECTED])
    run_ids = read_run_ids(connection, district)

    [(total,)] = connection.execute(
        "SELECT count(*) FROM places WHERE district = ?", [district]
    ).fetchall()
    lines = [f"{district}: {total} places, {len(places)} eligible"]
    for language in Language:
        verified = sum(story.lang == language for story in reviewed.stories)
        with_verdict = sum(key.endswith(f"--{language}") for key in reviewed.verdicts)
        waiting = sum(story.lang == language for story in rejected)
        lines += [
            f"  {language}: {verified} stories verified, {with_verdict} of them reviewed, "
            f"{unwritten_by_language.get(language, 0)} unwritten, {waiting} rejected in review",
            f"      {describe_stages(count_stages(connection, run_ids, language))}",
        ]
    lines += [f"  interest, {line}" for line in describe_interest(reviewed)]
    if run := open_run(connection, district):
        lines.append(f"  {run.id} is open: {remaining_stories(connection, run)} stories left")
    return "\n".join(lines)


def describe_interest(reviewed: Reviewed) -> list[str]:
    """The average interest score by kind of place, and by source that the stories cite."""
    scores: defaultdict[str, list[int]] = defaultdict(list)
    for story in reviewed.stories:
        if verdict := reviewed.verdicts.get(story.key):
            scores[reviewed.places[story.place_id].kind].append(verdict.interest)
            cited = {
                identifier.split("/")[1]
                for sentence in story.sentences
                for identifier in sentence.fact_ids
            }
            for source_id in cited:
                scores[source_id].append(verdict.interest)
    return [
        f"{name}: {sum(values) / len(values):.1f} ({len(values)} stories)"
        for name, values in sorted(scores.items())
    ]
