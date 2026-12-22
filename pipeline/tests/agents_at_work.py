"""Synthetic places, and agents that answer their batches, to test the runs."""

import json
from collections.abc import Collection
from pathlib import Path

from records import build, plaque

from lieudit_pipeline import cli, config
from lieudit_pipeline.db import open_database, save_build
from lieudit_pipeline.sources.base import SourceRecord

INSCRIPTION = "ICI VÉCUT ZÉLIE MARTIN, HORLOGÈRE. " * 8
DISTRICT = "paris-05"


def set_places(*records: SourceRecord) -> None:
    with open_database(config.DATABASE_PATH) as connection:
        save_build(connection, records, build(*records))


def plaques(count: int) -> list[SourceRecord]:
    return [plaque(str(9000 + n), retranscription=INSCRIPTION) for n in range(count)]


def write(*options: str) -> int:
    return cli.main(["write", "--district", DISTRICT, *options])


def query(sql: str) -> list[tuple[object, ...]]:
    with open_database(config.DATABASE_PATH) as connection:
        return connection.execute(sql).fetchall()


def run_directory() -> Path:
    """The directory of the last run."""
    return max(config.RUNS_DIRECTORY.iterdir(), key=lambda path: path.stat().st_ctime_ns)


def inputs() -> dict[str, list[dict[str, object]]]:
    """The items of each batch that waits for an agent."""
    return {
        path.name.removesuffix(".in.json"): json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(config.RUNS_DIRECTORY.glob("*/*.in.json"))
    }


def keys(batch: str) -> list[object]:
    return [item["key"] for item in inputs()[batch]]


def story(key: object, **changes: object) -> dict[str, object]:
    """A story that passes every check."""
    place_id = str(key).split("--")[0]
    return {
        "key": key,
        "teaser": "Une horlogère a vécu ici.",
        "sentences": [
            {"text": f"Zélie Martin {'a vécu ici ' * 14}.", "fact_ids": [inscription(place_id)]}
        ],
        "paragraph_breaks": [],
        "themes": ["people"],
    } | changes


def inscription(place_id: str) -> str:
    return f"{place_id}/paris-plaques/2"


def judgment(
    key: object, *, rejected: str = "", doubted: str = "", texts: int = 2
) -> dict[str, object]:
    """The verdicts on a story, whose first sentence can be rejected, or its teaser doubted."""
    judgments: list[dict[str, object]] = [
        {"index": index, "verdict": "supported", "reason": ""} for index in range(-1, texts - 1)
    ]
    if rejected:
        judgments[1] |= {"verdict": "partly-supported", "reason": rejected}
    if doubted:
        judgments[0] |= {"verdict": "uncertain", "reason": doubted}
    return {"key": key, "judgments": judgments}


def memorial_judgment(
    key: object, *, rejected: str = "", doubted: str = "", texts: int = 2
) -> dict[str, object]:
    """The verdicts of the memorial verifier, whose first sentence can break a rule, or whose
    teaser can be doubted."""
    judgments: list[dict[str, object]] = [
        {"index": index, "verdict": "compliant", "reason": ""} for index in range(-1, texts - 1)
    ]
    if rejected:
        judgments[1] |= {"verdict": "not-compliant", "reason": rejected}
    if doubted:
        judgments[0] |= {"verdict": "uncertain", "reason": doubted}
    return {"key": key, "judgments": judgments}


def answer(batch: str, *, without: int = 0, doubted: Collection[object] = ()) -> None:
    """Does the work of the agent of a batch, leaving out the last stories. The fact verifier
    doubts the teaser of the stories `doubted`."""
    rows = [
        story(key)
        if batch.startswith("w")
        else judgment(key, doubted="un fait ambigu" if key in doubted else "")
        if batch.startswith("v")
        else memorial_judgment(key)
        for key in keys(batch)
    ]
    write_output(batch, rows[: len(rows) - without])


def write_output(batch: str, content: object) -> None:
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
    (run_directory() / f"{batch}.out.json").write_text(text, encoding="utf-8")


def complete_run(doubted: Collection[object] = ()) -> None:
    """Answers every batch until nothing is left."""
    write()
    while inputs():
        for batch in inputs():
            answer(batch, doubted=doubted)
        write()


def age_runs() -> None:
    """The runs so far become those of another century: two runs of the same second collide."""
    with open_database(config.DATABASE_PATH) as connection:
        for table, column in (("runs", "id"), ("attempts", "run_id"), ("stories", "run_id")):
            connection.execute(f"UPDATE {table} SET {column} = replace({column}, '-20', '-19')")
    for directory in (config.RUNS_DIRECTORY, config.VERDICTS_DIRECTORY):
        for path in directory.glob("*-20*"):
            path.rename(path.with_name(path.name.replace("-20", "-19")))
