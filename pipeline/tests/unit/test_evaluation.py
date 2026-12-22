import json
from pathlib import Path

import duckdb
import pytest
from agents_at_work import (
    INSCRIPTION,
    answer,
    inputs,
    inscription,
    judgment,
    keys,
    memorial_judgment,
    plaques,
    set_places,
    story,
    write_output,
)
from records import build, plaque

from lieudit_pipeline import cli, config
from lieudit_pipeline.evaluation import EvaluationPlace, PlantedError, read_rows
from lieudit_pipeline.llm.checks import check_story
from lieudit_pipeline.llm.writer import data_block
from lieudit_pipeline.models import PlaceKind
from lieudit_pipeline.sources.base import SourceRecord

CONTROL = "plaque-8000--fr"


@pytest.fixture(autouse=True)
def second_version(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A second version of the prompts, next to copies of the real ones."""
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    source = config.REPOSITORY_ROOT / "pipeline/src/lieudit_pipeline/prompts"
    for path in source.iterdir():
        text = path.read_text(encoding="utf-8")
        (prompts / path.name).write_text(text, encoding="utf-8")
        (prompts / path.name.replace("-1.", "-2.")).write_text(text, encoding="utf-8")
    for module in ("lieudit_pipeline.llm.prompts", "lieudit_pipeline.evaluation"):
        monkeypatch.setattr(f"{module}.prompt_path", lambda name: prompts / name)


def set_evaluation(*records: SourceRecord, control: bool = True) -> None:
    result = build(*records)
    rows: list[dict[str, object]] = [
        {
            "place": place.model_dump(mode="json"),
            "facts": [
                fact.model_dump(mode="json") for fact in result.facts if fact.place_id == place.id
            ],
        }
        for place in result.places
    ]
    write_rows("places.jsonl", rows)
    if control:
        planted = build(plaque("8000", retranscription=INSCRIPTION))
        changed = story(CONTROL)
        row = {
            "key": CONTROL,
            "lang": "fr",
            "error": "invented cause",
            "index": 0,
            "data": data_block(planted.places[0], planted.facts),
            "story": changed,
        }
        write_rows("control.jsonl", [row])


def write_rows(name: str, rows: list[dict[str, object]]) -> None:
    config.EVALUATION_DIRECTORY.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    (config.EVALUATION_DIRECTORY / name).write_text(text, encoding="utf-8")


def annotate(place_id: str, *, must_use: tuple[str, ...] = (), traps: tuple[str, ...] = ()) -> None:
    write_rows(
        "annotations.jsonl",
        [{"place_id": place_id, "must_use": must_use, "traps": traps, "note": ""}],
    )


def evaluate(version: int = 1, *options: str) -> int:
    return cli.main(["eval", "--writer", str(version), "--verifier", "1", *options])


def complete_evaluation(version: int = 1, *, control_found: bool = True) -> None:
    evaluate(version)
    while inputs():
        for batch in inputs():
            if batch.startswith("w"):
                answer(batch)
            else:
                reason = "the cause is invented" if control_found else ""
                write_output(
                    batch,
                    [
                        judgment(key, rejected=reason if key == CONTROL else "")
                        for key in keys(batch)
                    ],
                )
        evaluate(version)


def report(version: int = 1) -> str:
    [path] = (config.EVALUATION_DIRECTORY / "reports").glob(f"*-writer-{version}-*.md")
    return path.read_text(encoding="utf-8")


def measures(text: str) -> dict[str, list[str]]:
    """The cells of the table of a report, by row."""
    rows = [line.strip("| ").split(" | ") for line in text.splitlines() if line.startswith("| ")]
    return {row[0]: row[1:] for row in rows}


def test_the_report_compares_two_versions() -> None:
    """AC-WRITE-16"""
    set_evaluation(*plaques(2))
    fact = inscription("plaque-9000")
    annotate("plaque-9000", must_use=(fact, "plaque-9000/paris-plaques/1"), traps=("ébéniste",))
    complete_evaluation(1, control_found=False)

    evaluate(2)
    for batch in inputs():
        rows = [story(key) for key in keys(batch)]
        for row in rows:
            if row["key"] == "plaque-9000--fr":
                row["teaser"] = "Un ébéniste ?"
            if row["key"] == "plaque-9001--fr":
                # Rejected three times: it cites nothing.
                row["sentences"] = [{"text": "Une phrase.", "fact_ids": []}]
        write_output(batch, rows)
    while inputs():
        evaluate(2)
        for batch in inputs():
            if batch.startswith("v"):
                write_output(
                    batch,
                    [
                        judgment(key, rejected="cause" if key == CONTROL else "")
                        for key in keys(batch)
                    ],
                )
            else:
                empty = [{"text": "Une phrase.", "fact_ids": []}]
                write_output(batch, [story(key, sentences=empty) for key in keys(batch)])

    text = report(2)
    table = measures(text)
    assert table["Stories verified"] == ["4 of 4 (100%)", "3 of 4 (75%)"]
    assert table["Rejected by the checks"] == ["0 of 4 (0%)", "3 of 6 (50%)"]
    assert table["Rejected by the verifier"] == ["0 of 4 (0%)", "0 of 3 (0%)"]
    assert table["Expected facts used"] == ["2 of 4 (50%)", "2 of 4 (50%)"]
    assert table["Stories with a trap"] == ["0 of 2 (0%)", "1 of 2 (50%)"]
    assert table["Control errors missed"] == ["1 of 1 (100%)", "0 of 1 (0%)"]
    assert "plaque-9000--fr: verified without plaque-9000/paris-plaques/1, then " in text
    assert "with ébéniste" in text
    assert "plaque-9001--fr: verified, then unwritten" in text
    assert "plaque-9001--en:" not in text
    assert f"- {CONTROL}" in report(1)


def test_the_evaluation_leaves_the_stories_and_the_configuration_alone() -> None:
    set_places(*plaques(1))
    set_evaluation(*plaques(1))
    before = config.WRITER_PROMPT, config.DATABASE_PATH, config.VERDICTS_DIRECTORY

    complete_evaluation(2)

    assert before == (config.WRITER_PROMPT, config.DATABASE_PATH, config.VERDICTS_DIRECTORY)
    with duckdb.connect(str(config.DATABASE_PATH)) as connection:
        assert connection.execute("SELECT count(*) FROM runs").fetchall() == [(0,)]


def test_the_control_errors_look_like_the_stories_to_verify() -> None:
    set_evaluation(*plaques(3))
    evaluate()
    for batch in inputs():
        assert CONTROL not in keys(batch)
        answer(batch)

    evaluate()

    items = {item["key"]: item for item in inputs()["v1-fr-1"]}
    assert len(items) == 4
    assert items[CONTROL].keys() == items["plaque-9000--fr"].keys()
    assert CONTROL not in keys("v1-en-1")


def test_a_control_without_judgments_is_asked_again() -> None:
    set_evaluation(*plaques(1))
    evaluate()
    for batch in inputs():
        answer(batch)
    evaluate()
    answer("v1-en-1")
    write_output("v1-fr-1", [judgment("plaque-9000--fr"), judgment(CONTROL, texts=1)])

    evaluate()

    assert list(inputs()) == ["v1-fr-2"]
    assert keys("v1-fr-2") == [CONTROL]


def test_the_maintainer_judges_the_stories_of_an_evaluation() -> None:
    set_evaluation(*plaques(1))
    complete_evaluation()
    versions = ["--eval", "--writer", "1", "--verifier", "1"]
    assert cli.main(["review", *versions, "--lang", "fr"]) == 0
    assert "plaque-9000--fr" in (config.REVIEWS_DIRECTORY / "eval-fr.md").read_text("utf-8")
    key = "plaque-9000--fr"
    error = ["--verdict", "error", "--sentences", "0"]
    cli.main(["review", *versions, "--record", key, *error])

    evaluate()

    table = measures(report())
    assert table["Faulty stories in review"] == ["1 of 1 (100%)"]
    assert table["Average interest"] == ["not scored"]
    assert len(list((config.EVALUATION_DIRECTORY / "reviews").iterdir())) == 1
    # A faulty story is measured, not written again.
    assert not inputs()


def test_a_dry_run_prepares_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    set_evaluation(*plaques(2))

    assert evaluate(1, "--dry-run") == 0

    assert "evaluation set: 4 stories left" in capsys.readouterr().out
    assert not config.RUNS_DIRECTORY.exists()
    assert not (config.EVALUATION_DIRECTORY / "reports").exists()


def test_an_unknown_version_or_a_missing_set_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert evaluate(3) == 1
    assert evaluate(1) == 1

    errors = capsys.readouterr().err.splitlines()
    assert errors == [
        "lieudit eval: no prompt writer-3.fr.md",
        "lieudit eval: data/eval/places.jsonl is missing",
    ]


@pytest.mark.parametrize(
    ("place_id", "fact"), [("plaque-1", ""), ("plaque-9000", "plaque-9000/paris-plaques/99")]
)
def test_an_annotation_that_matches_nothing_is_refused(
    place_id: str, fact: str, capsys: pytest.CaptureFixture[str]
) -> None:
    set_evaluation(*plaques(1))
    annotate(place_id, must_use=(fact,) if fact else ())

    assert evaluate() == 1

    assert not inputs()
    assert f"annotations.jsonl: {place_id}" in capsys.readouterr().err


def test_the_doubts_of_an_evaluation_are_listed() -> None:
    set_evaluation(*plaques(1))
    complete_evaluation()

    assert cli.main(["review", "--eval", "--writer", "1", "--verifier", "1"]) == 0

    text = (config.REVIEWS_DIRECTORY / "eval-doubts.md").read_text("utf-8")
    assert "eval: 0 stories doubted by a verifier" in text


def test_the_control_errors_of_tone_go_to_the_memorial_verifier() -> None:
    set_evaluation(*plaques(1))
    memorial = build(plaque("8100", retranscription="MORT POUR LA FRANCE. " * 12))
    row = {
        "key": "plaque-8100--fr",
        "lang": "fr",
        "error": "rhetorical question",
        "index": 0,
        "data": data_block(memorial.places[0], memorial.facts),
        "story": story("plaque-8100--fr"),
        "memorial": True,
    }
    with (config.EVALUATION_DIRECTORY / "control.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(row, ensure_ascii=False) + "\n")
    memorial_batches = []
    evaluate()
    while inputs():
        for batch in inputs():
            if batch.startswith("m"):
                memorial_batches.append(keys(batch))
                write_output(batch, [memorial_judgment(key) for key in keys(batch)])
            else:
                answer(batch)
        evaluate()

    assert memorial_batches == [["plaque-8100--fr"]]
    table = measures(report())
    assert table["Control errors missed"] == ["1 of 1 (100%)"]
    assert table["Control errors of tone missed"] == ["1 of 1 (100%)"]


def test_a_version_can_be_measured_without_memorial_verifier() -> None:
    set_evaluation(*plaques(1))

    assert evaluate(1, "--memorial-verifier", "0") == 0
    assert evaluate(1) == 0

    names = sorted(path.name for path in config.EVALUATION_WORK_DIRECTORY.iterdir())
    assert names == [
        "writer-1-sonnet-5-5--verifier-1-sonnet-5-5--memorial-verifier-1-sonnet-5-5.duckdb",
        "writer-1-sonnet-5-5--verifier-1-sonnet-5-5.duckdb",
    ]


def test_the_committed_set_covers_what_the_specification_asks() -> None:
    directory = config.REPOSITORY_ROOT / "data" / "eval"
    places = [row.place for row in read_rows(directory / "places.jsonl", EvaluationPlace)]
    controls = read_rows(directory / "control.jsonl", PlantedError)

    assert len({place.id for place in places}) == 56
    assert {place.kind for place in places} == set(PlaceKind)
    assert len({place.district for place in places}) >= 5
    assert sum(place.memorial for place in places) == 10
    assert len([row for row in controls if not row.memorial]) == 12
    assert len([row for row in controls if row.memorial]) == 6
    assert all(row.data.get("memorial") for row in controls if row.memorial)
    # Their keys must not collide with those of the stories written from the set.
    assert not {place.id for place in places} & {row.key.split("--")[0] for row in controls}


def test_the_planted_errors_are_invisible_to_the_checks() -> None:
    directory = config.REPOSITORY_ROOT / "data" / "eval"
    for row in read_rows(directory / "control.jsonl", PlantedError):
        failures = check_story(row.story, row.data, row.lang).failures
        assert [failure for failure in failures if not failure.startswith("body:")] == []
        assert row.index in range(len(row.story.sentences))


def test_a_version_without_memorial_verifier_leaves_the_controls_of_tone_out() -> None:
    set_evaluation(*plaques(1))
    memorial = build(plaque("8100", retranscription="MORT POUR LA FRANCE. " * 12))
    row = {
        "key": "plaque-8100--fr",
        "lang": "fr",
        "error": "rhetorical question",
        "index": 0,
        "data": data_block(memorial.places[0], memorial.facts),
        "story": story("plaque-8100--fr"),
        "memorial": True,
    }
    with (config.EVALUATION_DIRECTORY / "control.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(row, ensure_ascii=False) + "\n")

    evaluate(1, "--memorial-verifier", "0")
    while inputs():
        assert not [batch for batch in inputs() if batch.startswith("m")]
        for batch in inputs():
            answer(batch)
        evaluate(1, "--memorial-verifier", "0")

    table = measures(report())
    assert table["Control errors of tone missed"] == ["none"]
