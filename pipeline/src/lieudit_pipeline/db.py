"""The work database, data/work/lieudit.duckdb."""

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

import duckdb

from lieudit_pipeline.build.places import BuildResult
from lieudit_pipeline.sources.base import SourceRecord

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


def open_database(path: Path) -> duckdb.DuckDBPyConnection:
    path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(path)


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
