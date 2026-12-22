import json

import pytest
from agents_at_work import (
    DISTRICT,
    age_runs,
    answer,
    complete_run,
    inputs,
    keys,
    memorial_judgment,
    plaques,
    query,
    set_places,
    write,
    write_output,
)
from records import plaque

from lieudit_pipeline import cli, config

KEY = "plaque-9000--fr"


def review(*options: str) -> int:
    return cli.main(["review", "--district", DISTRICT, *options])


def record(key: str, verdict: str = "ok", *options: str) -> int:
    return cli.main(["review", "--record", key, "--verdict", verdict, *options])


def doubts() -> str:
    path = config.REVIEWS_DIRECTORY / f"{DISTRICT}-doubts.md"
    return path.read_text(encoding="utf-8")


def recorded() -> list[dict[str, object]]:
    lines = [
        line
        for path in config.VERDICTS_DIRECTORY.glob("*.jsonl")
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    return [json.loads(line) for line in lines]


def test_the_review_shows_the_doubts_with_the_facts_each_sentence_cites() -> None:
    set_places(*plaques(2))
    complete_run(doubted=[KEY])

    assert review() == 0

    text = doubts()
    assert "1 stories doubted by a verifier" in text
    assert f"`{KEY}`" in text
    assert "**teaser** Une horlogère a vécu ici." in text
    assert "- verifier, teaser: uncertain: un fait ambigu" in text
    assert "**0** Zélie Martin" in text
    assert "   - ICI VÉCUT ZÉLIE MARTIN, HORLOGÈRE." in text
    assert "plaque-9001" not in text


def test_a_verdict_is_recorded_with_everything_the_maintainer_said() -> None:
    """AC-WRITE-24"""
    set_places(*plaques(1))
    complete_run(doubted=[KEY])

    assert record(KEY, "error", "--sentences", "teaser,0", "--note", "Trop vague") == 0

    [verdict] = recorded()
    [(run_id,)] = query("SELECT id FROM runs")
    assert (config.VERDICTS_DIRECTORY / f"{run_id}.jsonl").exists()
    assert verdict.pop("date")
    assert verdict == {
        "run_id": run_id,
        "place_id": "plaque-9000",
        "lang": "fr",
        "verdict": "error",
        "sentences": [-1, 0],
        "note": "Trop vague",
    }
    assert query(f"SELECT status FROM stories WHERE place_id || '--' || lang = '{KEY}'") == [
        ("rejected",)
    ]


def test_an_ok_verdict_makes_the_story_verified() -> None:
    """AC-WRITE-24"""
    set_places(*plaques(1))
    complete_run(doubted=[KEY])
    assert query("SELECT status FROM stories WHERE lang = 'fr'") == [("needs-review",)]

    record(KEY)

    assert query("SELECT status FROM stories WHERE lang = 'fr'") == [("verified",)]


def test_a_second_verdict_replaces_the_first() -> None:
    set_places(*plaques(2))
    complete_run(doubted=[KEY, "plaque-9001--fr"])
    record(KEY, "error", "--sentences", "0")
    record("plaque-9001--fr")

    record(KEY, "ok")

    assert [(row["place_id"], row["verdict"]) for row in recorded()] == [
        ("plaque-9000", "ok"),
        ("plaque-9001", "ok"),
    ]
    assert query("SELECT DISTINCT status FROM stories") == [("verified",)]


def test_a_story_found_faulty_is_written_again() -> None:
    set_places(*plaques(2))
    complete_run(doubted=[KEY])

    record(KEY, "error", "--sentences", "0")
    age_runs()
    write()

    [(keys,)] = query("SELECT keys FROM runs WHERE closed_at IS NULL")
    assert keys == [KEY]


def test_a_story_settled_by_the_maintainer_leaves_the_review_file() -> None:
    set_places(*plaques(2))
    complete_run(doubted=[KEY, "plaque-9001--fr"])
    record(KEY)

    review()

    assert KEY not in doubts()
    assert "plaque-9001--fr" in doubts()


def test_a_story_written_again_is_reviewed_only_if_doubted_again() -> None:
    set_places(*plaques(1))
    complete_run(doubted=[KEY])
    record(KEY, "error", "--sentences", "0")
    age_runs()

    complete_run()
    review()

    assert KEY not in doubts()
    assert query("SELECT DISTINCT status FROM stories") == [("verified",)]


def test_the_doubts_of_the_memorial_verifier_are_shown() -> None:
    memorial = plaque("9100", retranscription="MORT POUR LA FRANCE. " * 12)
    set_places(memorial)
    write()
    while inputs():
        for batch in inputs():
            if batch.startswith("m"):
                rows = [memorial_judgment(key, doubted="un mot ambigu") for key in keys(batch)]
                write_output(batch, rows)
            else:
                answer(batch)
        write()

    review()

    assert "- memorial verifier, teaser: uncertain: un mot ambigu" in doubts()
    assert "plaque-9100--en" in doubts()


def test_an_open_run_is_finished_before_its_review(capsys: pytest.CaptureFixture[str]) -> None:
    set_places(*plaques(1))
    write()

    assert review() == 1

    assert "is not complete" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--record", "plaque-1--fr", "--verdict", "ok"], "no story to review"),
        (["--record", KEY], "needs --verdict"),
        (["--record", KEY, "--verdict", "error"], "an error names its faulty sentences"),
        (
            ["--record", KEY, "--verdict", "ok", "--sentences", "0"],
            "an error names its faulty sentences",
        ),
        (["--record", KEY, "--verdict", "error", "--sentences", "8"], "has no sentence 8"),
        (["--district", DISTRICT, "--lang", "fr"], "only the evaluation set is reviewed"),
        ([], "--district or --eval is missing"),
    ],
)
def test_a_verdict_that_makes_no_sense_is_refused(
    arguments: list[str], message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    set_places(*plaques(1))
    complete_run(doubted=[KEY])

    assert cli.main(["review", *arguments]) == 1

    assert message in capsys.readouterr().err
    assert recorded() == []


def test_the_sentences_are_numbers_or_the_teaser(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        record(KEY, "error", "--sentences", "first")

    assert "not a list of sentences" in capsys.readouterr().err


def test_the_statistics_give_the_state_of_the_stories(capsys: pytest.CaptureFixture[str]) -> None:
    set_places(*plaques(3), plaque("9300"))
    complete_run(doubted=[KEY, "plaque-9001--fr", "plaque-9002--fr"])
    record(KEY, "ok")
    record("plaque-9001--fr", "error", "--sentences", "0")
    age_runs()
    write()
    capsys.readouterr()

    assert cli.main(["stats"]) == 0

    output = capsys.readouterr().out
    assert "paris-05: 4 places, 3 eligible" in output
    assert (
        "fr: 1 stories verified, 1 of them reviewed, 1 to review, 0 unwritten, 1 rejected" in output
    )
    assert "en: 3 stories verified, 0 of them reviewed, 0 to review" in output
    assert (
        "by the checks: 0 of 3 (0%), by the verifier: 0 of 3 (0%), doubted by it: 3 of 3 (100%), "
        "by the memorial verifier: none, doubted by it: none, 0 retries" in output
    )
    assert "rejected by attempt: 1: 0 of 3 (0%)" in output
    assert "interest" not in output
    assert "is open: 1 stories left" in output


def test_the_statistics_keep_the_interest_scored_before(
    capsys: pytest.CaptureFixture[str],
) -> None:
    set_places(*plaques(1))
    complete_run()
    [(run_id,)] = query("SELECT id FROM runs")
    path = config.VERDICTS_DIRECTORY / f"{run_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    verdict = {
        "run_id": run_id,
        "seed": 7,
        "place_id": "plaque-9000",
        "lang": "fr",
        "verdict": "ok",
        "sentences": [],
        "interest": 3,
        "note": "",
        "date": "2026-12-14",
    }
    path.write_text(json.dumps(verdict) + "\n", encoding="utf-8")

    cli.main(["stats"])

    output = capsys.readouterr().out
    assert "interest, paris-plaques: 3.0 (1 stories)" in output
    assert "interest, plaque: 3.0 (1 stories)" in output


def test_a_story_that_waits_for_its_verifier_is_not_rejected(
    capsys: pytest.CaptureFixture[str],
) -> None:
    set_places(*plaques(1))
    write()
    for batch in inputs():
        answer(batch)
    write()
    capsys.readouterr()

    cli.main(["stats"])

    assert "by the checks: 0 of 1 (0%), by the verifier: none" in capsys.readouterr().out


def test_the_statistics_without_any_run(capsys: pytest.CaptureFixture[str]) -> None:
    set_places(*plaques(1))

    cli.main(["stats"])

    assert capsys.readouterr().out == "No story yet.\n"
