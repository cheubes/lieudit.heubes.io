import json

import pytest
from agents_at_work import (
    DISTRICT,
    age_runs,
    answer,
    complete_run,
    inputs,
    plaques,
    query,
    set_places,
    write,
)
from records import plaque

from lieudit_pipeline import cli, config

KEY = "plaque-9000--fr"


def review(*options: str) -> int:
    return cli.main(["review", "--district", DISTRICT, *options])


def record(key: str, verdict: str = "ok", interest: str = "2", *options: str) -> int:
    arguments = ["--record", key, "--verdict", verdict, "--interest", interest, *options]
    return cli.main(["review", *arguments])


def sample(language: str = "fr") -> str:
    path = config.REVIEWS_DIRECTORY / f"{DISTRICT}-{language}.md"
    return path.read_text(encoding="utf-8")


def recorded() -> list[dict[str, object]]:
    lines = [
        line
        for path in config.VERDICTS_DIRECTORY.glob("*.jsonl")
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    return [json.loads(line) for line in lines]


def test_the_review_shows_each_sentence_with_the_facts_it_cites() -> None:
    set_places(*plaques(1))
    complete_run()

    assert review("--lang", "fr", "--seed", "7") == 0

    text = sample()
    assert "1 stories to review (seed 7)" in text
    assert f"`{KEY}`" in text
    assert "**teaser** Une horlogère a vécu ici." in text
    assert "**0** Zélie Martin" in text
    assert "   - ICI VÉCUT ZÉLIE MARTIN, HORLOGÈRE." in text


def test_a_verdict_is_recorded_with_everything_the_maintainer_said() -> None:
    """AC-WRITE-14"""
    set_places(*plaques(1))
    complete_run()
    review("--lang", "fr", "--seed", "7")

    assert record(KEY, "error", "1", "--sentences", "teaser,0", "--note", "Trop vague") == 0

    [verdict] = recorded()
    [(run_id,)] = query("SELECT id FROM runs")
    assert (config.VERDICTS_DIRECTORY / f"{run_id}.jsonl").exists()
    assert verdict.pop("date")
    assert verdict == {
        "run_id": run_id,
        "seed": 7,
        "place_id": "plaque-9000",
        "lang": "fr",
        "verdict": "error",
        "sentences": [-1, 0],
        "interest": 1,
        "note": "Trop vague",
    }


def test_a_second_verdict_replaces_the_first() -> None:
    set_places(*plaques(2))
    complete_run()
    record(KEY, "error", "1", "--sentences", "0")
    record("plaque-9001--fr")

    record(KEY, "ok", "3")

    assert [(row["place_id"], row["verdict"]) for row in recorded()] == [
        ("plaque-9000", "ok"),
        ("plaque-9001", "ok"),
    ]
    assert query("SELECT DISTINCT status FROM stories") == [("verified",)]


def test_a_story_found_faulty_is_written_again() -> None:
    set_places(*plaques(2))
    complete_run()

    record(KEY, "error", "1", "--sentences", "0")
    age_runs()
    write()

    [(keys,)] = query("SELECT keys FROM runs WHERE closed_at IS NULL")
    assert keys == [KEY]


def test_a_reviewed_story_leaves_the_review_file() -> None:
    set_places(*plaques(2))
    complete_run()
    record(KEY)

    review("--lang", "fr")

    assert KEY not in sample()
    assert "plaque-9001--fr" in sample()


def test_a_story_written_again_needs_a_new_verdict() -> None:
    set_places(*plaques(1))
    complete_run()
    record(KEY, "error", "1", "--sentences", "0")
    age_runs()

    complete_run()
    review("--lang", "fr")

    assert KEY in sample()


def test_the_sample_is_drawn_once_for_a_district() -> None:
    set_places(*plaques(30))
    complete_run()

    review("--lang", "fr", "--sample", "5", "--seed", "3")
    first = sample()
    review("--lang", "fr", "--sample", "5")

    assert first.count("\n## ") == 5
    assert sample() == first
    review("--lang", "fr", "--sample", "5", "--seed", "4")
    assert sample() != first


def test_the_memorial_review_holds_every_story_of_the_memorial_places() -> None:
    memorial = plaque("9100", retranscription="MORT POUR LA FRANCE. " * 12)
    set_places(*plaques(1), memorial)
    complete_run()

    review("--memorial")

    text = (config.REVIEWS_DIRECTORY / f"{DISTRICT}-memorial.md").read_text(encoding="utf-8")
    assert "plaque-9100--fr" in text
    assert "plaque-9100--en" in text
    assert "plaque-9000" not in text
    record("plaque-9100--fr")
    assert recorded()[0]["seed"] is None


def test_an_open_run_is_finished_before_its_review(capsys: pytest.CaptureFixture[str]) -> None:
    set_places(*plaques(1))
    write()

    assert review("--lang", "fr") == 1
    assert review("--memorial") == 1

    assert "is not complete" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--record", "plaque-1--fr", "--verdict", "ok", "--interest", "2"], "no verified story"),
        (["--record", KEY, "--verdict", "ok"], "needs --verdict and --interest"),
        (
            ["--record", KEY, "--verdict", "error", "--interest", "2"],
            "an error names its faulty sentences",
        ),
        (
            ["--record", KEY, "--verdict", "ok", "--interest", "2", "--sentences", "0"],
            "an error names its faulty sentences",
        ),
        (
            ["--record", KEY, "--verdict", "error", "--interest", "2", "--sentences", "8"],
            "has no sentence 8",
        ),
        (["--lang", "fr"], "--district or --eval is missing"),
    ],
)
def test_a_verdict_that_makes_no_sense_is_refused(
    arguments: list[str], message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    set_places(*plaques(1))
    complete_run()

    assert cli.main(["review", *arguments]) == 1

    assert message in capsys.readouterr().err
    assert recorded() == []


def test_the_sentences_are_numbers_or_the_teaser(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        record(KEY, "error", "1", "--sentences", "first")

    assert "not a list of sentences" in capsys.readouterr().err


def test_the_statistics_give_the_state_of_the_stories(capsys: pytest.CaptureFixture[str]) -> None:
    set_places(*plaques(2), plaque("9300"))
    complete_run()
    record(KEY, "ok", "3")
    record("plaque-9001--fr", "error", "1", "--sentences", "0")
    age_runs()
    write()
    capsys.readouterr()

    assert cli.main(["stats"]) == 0

    output = capsys.readouterr().out
    assert "paris-05: 3 places, 2 eligible" in output
    assert "fr: 1 stories verified, 1 of them reviewed, 0 unwritten, 1 rejected" in output
    assert "en: 2 stories verified, 0 of them reviewed" in output
    assert "by the checks: 0 of 2 (0%), by the verifier: 0 of 2 (0%), 0 retries" in output
    assert "interest, paris-plaques: 3.0 (1 stories)" in output
    assert "interest, plaque: 3.0 (1 stories)" in output
    assert "is open: 1 stories left" in output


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
