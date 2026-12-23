"""The work database, data/work/lieudit.duckdb."""

import json
import logging
import time
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

import duckdb

from lieudit_pipeline import config
from lieudit_pipeline.build.places import BuildResult
from lieudit_pipeline.models import Fact, Place, Story
from lieudit_pipeline.sources.base import SourceRecord

logger = logging.getLogger(__name__)

# Rebuilt from scratch by each build.
BUILD_TABLES = {
    "records": {"source_id": "VARCHAR", "record_id": "VARCHAR", "fields": "JSON"},
    "places": {
        "id": "VARCHAR",
        "kind": "VARCHAR",
        "name": "VARCHAR",
        "lat": "DOUBLE",
        "lon": "DOUBLE",
        "district": "VARCHAR",
        "address": "VARCHAR",
        "themes": "VARCHAR[]",
        "sources": "VARCHAR[]",
        "eligible": "BOOLEAN",
        "memorial": "BOOLEAN",
    },
    "facts": {
        "id": "VARCHAR",
        "place_id": "VARCHAR",
        "kind": "VARCHAR",
        "text": "VARCHAR",
        "date": "VARCHAR",
        "narrative": "BOOLEAN",
        "source_id": "VARCHAR",
        "source_record_id": "VARCHAR",
        "source_url": "VARCHAR",
        "retrieved_at": "VARCHAR",
    },
    "dropped": {"source_id": "VARCHAR", "record_id": "VARCHAR", "reason": "VARCHAR"},
}

# The work of the agents: kept by every build.
STORY_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id VARCHAR PRIMARY KEY,
    -- Null for the evaluation set.
    district VARCHAR,
    keys VARCHAR[] NOT NULL,
    created_at VARCHAR NOT NULL,
    closed_at VARCHAR
);
CREATE TABLE IF NOT EXISTS attempts (
    run_id VARCHAR,
    place_id VARCHAR,
    lang VARCHAR,
    attempt INTEGER,
    input_hash VARCHAR NOT NULL,
    output JSON NOT NULL,
    failures VARCHAR[] NOT NULL,
    judgments JSON,
    status VARCHAR,
    model VARCHAR NOT NULL,
    prompt_version VARCHAR NOT NULL,
    verifier_model VARCHAR,
    verifier_prompt VARCHAR,
    created_at VARCHAR NOT NULL,
    memorial_judgments JSON,
    memorial_verifier_prompt VARCHAR,
    PRIMARY KEY (run_id, place_id, lang, attempt)
);
-- Added by ADR-0069 to the databases made before it.
ALTER TABLE attempts ADD COLUMN IF NOT EXISTS memorial_judgments JSON;
ALTER TABLE attempts ADD COLUMN IF NOT EXISTS memorial_verifier_prompt VARCHAR;
CREATE TABLE IF NOT EXISTS control_judgments (
    run_id VARCHAR,
    key VARCHAR,
    judgments JSON NOT NULL,
    PRIMARY KEY (run_id, key)
);
CREATE TABLE IF NOT EXISTS review_seeds (
    district VARCHAR,
    lang VARCHAR,
    seed INTEGER NOT NULL,
    PRIMARY KEY (district, lang)
);
CREATE TABLE IF NOT EXISTS stories (
    place_id VARCHAR,
    lang VARCHAR,
    status VARCHAR NOT NULL,
    input_hash VARCHAR NOT NULL,
    run_id VARCHAR NOT NULL,
    attempt INTEGER NOT NULL,
    PRIMARY KEY (place_id, lang)
);
"""


class DatabaseLockedError(RuntimeError):
    pass


def open_database(path: Path) -> duckdb.DuckDBPyConnection:
    """Waits while another command holds the database: DuckDB admits one process at a time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + config.DATABASE_LOCK_WAIT_SECONDS
    waiting = False
    while True:
        try:
            connection = duckdb.connect(path)
            break
        except duckdb.IOException as error:
            if "Could not set lock" not in str(error):
                raise
            if time.monotonic() >= deadline:
                raise DatabaseLockedError(f"{path.name} is held by another command") from error
            if not waiting:
                logger.info("%s is held by another command, waiting", path.name)
                waiting = True
            time.sleep(config.DATABASE_LOCK_POLL_SECONDS)
    connection.execute(STORY_SCHEMA)
    return connection


def read_eligible_places(
    connection: duckdb.DuckDBPyConnection, district: str | None = None
) -> list[Place]:
    """The eligible places of a district, or of the whole database."""
    rows = _select(
        connection,
        "SELECT * FROM places WHERE eligible AND (? IS NULL OR district = ?) ORDER BY id",
        [district, district],
    )
    return [Place.model_validate(row) for row in rows]


def read_facts(
    connection: duckdb.DuckDBPyConnection, place_ids: Iterable[str]
) -> dict[str, list[Fact]]:
    """The facts of each place, in the order of their sources."""
    rows = _select(
        connection,
        "SELECT * FROM facts WHERE place_id IN (SELECT unnest(?::VARCHAR[])) ORDER BY rowid",
        [list(place_ids)],
    )
    facts: dict[str, list[Fact]] = {}
    for row in rows:
        fact = Fact.model_validate(row)
        facts.setdefault(fact.place_id, []).append(fact)
    return facts


def read_stories(connection: duckdb.DuckDBPyConnection, place_ids: Iterable[str]) -> list[Story]:
    """The stories that the agents accepted or doubted, those that the maintainer rejected since
    included."""
    rows = connection.execute(
        "SELECT place_id, lang, attempts.output, model, verifier_model, prompt_version, "
        "verifier_prompt, attempts.input_hash, created_at, stories.status, stories.attempt, "
        "stories.run_id, memorial_verifier_prompt "
        "FROM stories JOIN attempts USING (place_id, lang, run_id, attempt) "
        "WHERE stories.status IN ('verified', 'needs-review', 'rejected') "
        "AND place_id IN (SELECT unnest(?::VARCHAR[])) "
        "ORDER BY place_id, lang",
        [list(place_ids)],
    ).fetchall()
    return [
        Story.model_validate_json(
            json.dumps(
                {
                    "place_id": row[0],
                    "lang": row[1],
                    **{name: value for name, value in json.loads(row[2]).items() if name != "key"},
                    "model": row[3],
                    "verifier_model": row[4],
                    "prompt_version": row[5],
                    "verifier_prompt_version": row[6],
                    "memorial_verifier_prompt_version": row[12],
                    "input_hash": row[7],
                    "generated_at": row[8],
                    "status": row[9],
                    "attempts": row[10],
                    "run_id": row[11],
                }
            )
        )
        for row in rows
    ]


def _select(
    connection: duckdb.DuckDBPyConnection, query: str, parameters: Sequence[object]
) -> list[dict[str, object]]:
    cursor = connection.execute(query, list(parameters))
    names = [column[0] for column in cursor.description or ()]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def save_build(
    connection: duckdb.DuckDBPyConnection, records: Iterable[SourceRecord], result: BuildResult
) -> None:
    """Replace the result of the previous build, all or nothing."""
    tables: dict[str, list[Mapping[str, object]]] = {
        "records": [
            {
                "source_id": record.source_id,
                "record_id": record.record_id,
                "fields": json.dumps(record.fields, ensure_ascii=False),
            }
            for record in records
        ],
        "places": [place.model_dump(mode="json") for place in result.places],
        "facts": [fact.model_dump(mode="json") for fact in result.facts],
        "dropped": [record.model_dump(mode="json") for record in result.dropped],
    }
    connection.execute("BEGIN")
    try:
        for table, rows in tables.items():
            _replace_table(connection, table, rows)
        connection.execute("COMMIT")
    except duckdb.Error:
        connection.execute("ROLLBACK")
        raise


def _replace_table(
    connection: duckdb.DuckDBPyConnection, table: str, rows: Sequence[Mapping[str, object]]
) -> None:
    columns = BUILD_TABLES[table]
    definition = ", ".join(f'"{name}" {type_}' for name, type_ in columns.items())
    connection.execute(f"CREATE OR REPLACE TABLE {table} ({definition})")
    # One list per column: much faster than one statement per row.
    values = ", ".join(
        f"unnest(?::{'VARCHAR' if type_ == 'JSON' else type_}[])" for type_ in columns.values()
    )
    connection.execute(
        f"INSERT INTO {table} SELECT {values}", [[row[name] for row in rows] for name in columns]
    )
