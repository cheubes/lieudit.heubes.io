import json
from pathlib import Path

import pytest
from agents_at_work import (
    INSCRIPTION,
    age_runs,
    answer,
    complete_run,
    inputs,
    inscription,
    judgment,
    keys,
    memorial_judgment,
    plaques,
    query,
    run_directory,
    set_places,
    story,
    write,
    write_output,
)
from records import plaque

from lieudit_pipeline import config

KEY = "plaque-9000--fr"


def start(places: int = 1) -> None:
    """A run whose stories are written and wait for a verifier."""
    set_places(*plaques(places))
    write("--lang", "fr")
    answer("w1-fr-1")
    write()


def test_verifier_gets_each_text_with_its_facts_and_their_kind(
    capsys: pytest.CaptureFixture[str],
) -> None:
    start()

    [item] = inputs()["v1-fr-1"]
    assert item.keys() == {"key", "place", "address", "items"}
    assert item["place"] == "Zélie Martin"
    teaser, sentence = item["items"]  # type: ignore[misc]
    assert teaser["index"] == -1  # type: ignore[has-type]
    assert len(teaser["facts"]) == 2  # type: ignore[has-type]
    assert sentence["facts"] == [  # type: ignore[has-type]
        {"source": "paris-plaques", "kind": "inscription", "text": INSCRIPTION.strip()}
    ]
    output = capsys.readouterr().out
    prompts = Path(config.__file__).parent / "prompts"
    assert f"story-verifier v1-fr-1\n  Instructions: {prompts / 'verifier-2.md'}" in output
    assert "writer-2" not in output.split("story-verifier")[1]


def test_verifier_is_told_the_names_to_check() -> None:
    set_places(*plaques(1))
    write("--lang", "en")
    key = "plaque-9000--en"
    text = {"text": f"Zélie Martin, Clockmaker, {'lived here ' * 20}.", "fact_ids": []}
    text["fact_ids"] = [inscription("plaque-9000")]
    write_output("w1-en-1", [story(key, sentences=[text], teaser="She lived here.")])

    write()

    [item] = inputs()["v1-en-1"]
    teaser, sentence = item["items"]  # type: ignore[misc]
    assert "names_to_check" not in teaser  # type: ignore[has-type]
    assert sentence["names_to_check"] == ["Clockmaker"]  # type: ignore[has-type]


def test_supported_story_is_verified_and_closes_the_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    start()
    answer("v1-fr-1")
    capsys.readouterr()

    write()

    assert query("SELECT place_id, lang, status, attempt FROM stories") == [
        ("plaque-9000", "fr", "verified", 1)
    ]
    assert query("SELECT verifier_model, verifier_prompt FROM attempts") == [
        (config.VERIFIER_MODEL, "verifier-2")
    ]
    assert query("SELECT count(*) FROM runs WHERE closed_at IS NOT NULL") == [(1,)]
    output = capsys.readouterr().out
    assert "1 of 1 stories verified, 0 unwritten" in output
    assert "The run is complete" in output


@pytest.mark.parametrize("verdict", ["partly-supported", "not-supported"])
def test_any_other_verdict_rejects_the_story_with_its_reasons(verdict: str) -> None:
    """AC-WRITE-08"""
    start(2)
    rejected = judgment(KEY, rejected='"ici": not in the facts')
    rejected["judgments"][1]["verdict"] = verdict  # type: ignore[index]
    write_output("v1-fr-1", [rejected, judgment("plaque-9001--fr")])

    write()

    reason = f'sentence 0: {verdict}: "ici": not in the facts'
    assert query("SELECT status, failures FROM attempts ORDER BY place_id") == [
        ("rejected", [reason]),
        ("verified", []),
    ]
    [item] = inputs()["w2-fr-1"]
    assert item["key"] == KEY
    assert item["reasons"] == [reason]
    assert item["rejected"] == story(KEY)
    assert item.keys() == {"key", "data", "rejected", "reasons"}


def test_failed_check_rejects_the_story_before_any_verification() -> None:
    """AC-WRITE-05, AC-WRITE-06, AC-WRITE-07"""
    set_places(*plaques(1))
    write("--lang", "fr")
    sentences = [
        {"text": "En 1999.", "fact_ids": [inscription("plaque-9000")]},
        {"text": "Rien.", "fact_ids": []},
    ]
    write_output("w1-fr-1", [story(KEY, sentences=sentences)])

    write()

    assert list(inputs()) == ["w2-fr-1"]
    [item] = inputs()["w2-fr-1"]
    assert item["reasons"] == [
        "sentence 0: numbers absent from its facts: 1999",
        "sentence 1: cites no fact",
        "body: 3 words, 40 to 160 expected",
    ]


def test_second_writing_comes_with_its_own_instructions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    start()
    write_output("v1-fr-1", [judgment(KEY, rejected="no")])
    capsys.readouterr()

    write()

    prompts = Path(config.__file__).parent / "prompts"
    assert (
        f"story-writer w2-fr-1\n  Instructions: {prompts / 'writer-2.fr.md'}\n"
        f"  Instructions: {prompts / 'retry-1.fr.md'}\n"
    ) in capsys.readouterr().out


def test_story_rejected_three_times_is_unwritten(capsys: pytest.CaptureFixture[str]) -> None:
    """AC-WRITE-09"""
    start(2)
    for attempt in (1, 2, 3):
        rows = [
            judgment(key, rejected=f"reason {attempt}" if key == KEY else "")
            for key in keys(f"v{attempt}-fr-1")
        ]
        write_output(f"v{attempt}-fr-1", rows)
        write()
        if attempt < 3:
            [item] = inputs()[f"w{attempt + 1}-fr-1"]
            assert item["reasons"] == [f"sentence 0: partly-supported: reason {attempt}"]
            answer(f"w{attempt + 1}-fr-1")
            write()

    assert inputs() == {}
    assert query("SELECT place_id, status, attempt FROM stories ORDER BY place_id") == [
        ("plaque-9000", "unwritten", 3),
        ("plaque-9001", "verified", 1),
    ]
    assert query("SELECT count(*) FROM attempts") == [(4,)]
    assert "1 of 2 stories verified, 1 unwritten" in capsys.readouterr().out

    write("--lang", "fr")
    assert inputs() == {}


def test_checks_and_verdicts_share_the_three_attempts() -> None:
    """AC-WRITE-09"""
    set_places(*plaques(1))
    write("--lang", "fr")
    write_output("w1-fr-1", [story(KEY, teaser="x" * 141)])
    write()
    answer("w2-fr-1")
    write()
    write_output("v2-fr-1", [judgment(KEY, rejected="no")])
    write()
    write_output("w3-fr-1", [story(KEY, themes=["ghosts"])])

    write()

    assert inputs() == {}
    assert query("SELECT status, attempt FROM stories") == [("unwritten", 3)]


def test_unwritten_story_is_written_again_on_request() -> None:
    """AC-WRITE-25"""
    set_places(*plaques(1))
    write("--lang", "fr")
    for attempt in (1, 2, 3):
        write_output(f"w{attempt}-fr-1", [story(KEY, teaser="x" * 141)])
        write()
    assert query("SELECT status, attempt FROM stories") == [("unwritten", 3)]
    age_runs()

    write("--lang", "fr")
    assert query("SELECT count(*) FROM runs") == [(1,)]

    write("--lang", "fr", "--unwritten")

    [item] = inputs()["w1-fr-1"]
    assert item.keys() == {"key", "data"}
    assert item["key"] == KEY
    assert query("SELECT count(*) FROM runs") == [(2,)]


@pytest.mark.parametrize(
    "row",
    [
        {"key": KEY, "judgments": [{"index": -1, "verdict": "supported", "reason": ""}]},
        {"key": KEY, "judgments": []},
        {"key": KEY, "judgments": [{"index": 0, "verdict": "maybe", "reason": ""}]},
        {"key": KEY},
        judgment(KEY, texts=3),
    ],
    ids=["missing", "empty", "verdict", "schema", "extra"],
)
def test_incomplete_judgments_go_to_a_new_verifier_and_cost_no_attempt(
    row: dict[str, object],
) -> None:
    """AC-WRITE-17"""
    start()
    write_output("v1-fr-1", [row])

    write()

    assert list(inputs()) == ["v1-fr-2"]
    assert query("SELECT status, attempt FROM attempts") == [(None, 1)]


def test_judgments_of_a_story_whose_facts_changed_are_ignored() -> None:
    """AC-WRITE-17"""
    start()
    answer("v1-fr-1")
    set_places(plaque("9000", retranscription=f"{INSCRIPTION} 1901"))

    write()

    assert list(inputs()) == ["w1-fr-2"]
    assert query("SELECT count(*) FROM stories") == [(0,)]


def test_late_judgments_of_an_earlier_attempt_are_ignored() -> None:
    start()
    write_output("v1-fr-1", [judgment(KEY, rejected="no")])
    write()
    answer("w2-fr-1")
    write()
    assert list(inputs()) == ["v2-fr-1"]
    done = run_directory() / "done"
    (done / "v1-fr-1.in.json").rename(run_directory() / "v1-fr-9.in.json")
    write_output("v1-fr-9", [judgment(KEY)])

    write()

    assert list(inputs()) == ["v2-fr-1"]
    assert query("SELECT status FROM attempts WHERE attempt = 2") == [(None,)]


def test_whole_run_in_both_languages() -> None:
    set_places(*plaques(12))

    complete_run()

    assert query("SELECT lang, status, count(*) FROM stories GROUP BY ALL ORDER BY lang") == [
        ("en", "verified", 12),
        ("fr", "verified", 12),
    ]
    done = {path.name for path in config.RUNS_DIRECTORY.glob("*/done/*")}
    assert len(done) == 16
    for path in config.RUNS_DIRECTORY.glob("*/done/*"):
        assert json.loads(path.read_text(encoding="utf-8"))


MEMORIAL = "plaque-9100--fr"


def start_memorial() -> None:
    """A run whose memorial story waits for its fact verifier."""
    set_places(plaque("9100", retranscription="MORT POUR LA FRANCE. " * 12))
    write("--lang", "fr")
    answer("w1-fr-1")
    write()


def test_a_doubt_puts_the_story_in_review_without_costing_an_attempt(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-WRITE-22"""
    start(2)
    write_output("v1-fr-1", [judgment(KEY, doubted="un fait ambigu"), judgment("plaque-9001--fr")])
    capsys.readouterr()

    write()

    assert query("SELECT place_id, status, attempt FROM stories ORDER BY place_id") == [
        ("plaque-9000", "needs-review", 1),
        ("plaque-9001", "verified", 1),
    ]
    assert inputs() == {}
    assert "1 of 2 stories verified, 0 unwritten, 1 to review" in capsys.readouterr().out
    assert write("--lang", "fr", "--dry-run") == 0
    assert "0 stories left" in capsys.readouterr().out


def test_a_rejection_wins_over_a_doubt() -> None:
    """AC-WRITE-22"""
    start()
    both = judgment(KEY, rejected="absent des faits", doubted="un fait ambigu")
    write_output("v1-fr-1", [both])

    write()

    [(status, failures)] = query("SELECT status, failures FROM attempts")
    assert status == "rejected"
    assert failures == [
        "teaser: uncertain: un fait ambigu",
        "sentence 0: partly-supported: absent des faits",
    ]
    assert list(inputs()) == ["w2-fr-1"]


def test_a_memorial_story_goes_to_the_memorial_verifier(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-WRITE-23"""
    start_memorial()
    answer("v1-fr-1")
    capsys.readouterr()

    write()

    [item] = inputs()["m1-fr-1"]
    assert item.keys() == {"key", "place", "address", "facts", "items"}
    assert json.loads(json.dumps(item["items"])) == [
        {"index": -1, "sentence": "Une horlogère a vécu ici."},
        {"index": 0, "sentence": f"Zélie Martin {'a vécu ici ' * 14}."},
    ]
    assert json.loads(json.dumps(item["facts"]))[1]["kind"] == "inscription"
    prompts = Path(config.__file__).parent / "prompts"
    output = capsys.readouterr().out
    assert f"story-verifier m1-fr-1\n  Instructions: {prompts / 'memorial-verifier-1.md'}" in output
    assert query("SELECT count(*) FROM stories") == [(0,)]

    answer("m1-fr-1")
    write()

    assert query("SELECT status FROM stories") == [("verified",)]
    assert query("SELECT memorial_verifier_prompt FROM attempts") == [("memorial-verifier-1",)]


def test_a_breach_of_tone_rejects_the_memorial_story() -> None:
    """AC-WRITE-23"""
    start_memorial()
    answer("v1-fr-1")
    write()
    write_output("m1-fr-1", [memorial_judgment(MEMORIAL, rejected="effet de récit")])

    write()

    reason = "sentence 0: not-compliant: effet de récit"
    assert query("SELECT status, failures FROM attempts") == [("rejected", [reason])]
    [item] = inputs()["w2-fr-1"]
    assert item["reasons"] == [reason]


@pytest.mark.parametrize("doubted_by", ["verifier", "memorial verifier"])
def test_a_doubt_of_either_verifier_puts_the_memorial_story_in_review(doubted_by: str) -> None:
    """AC-WRITE-23"""
    start_memorial()
    doubt = "un doute" if doubted_by == "verifier" else ""
    write_output("v1-fr-1", [judgment(MEMORIAL, doubted=doubt)])
    write()
    doubt = "un doute" if doubted_by == "memorial verifier" else ""
    write_output("m1-fr-1", [memorial_judgment(MEMORIAL, doubted=doubt)])

    write()

    assert query("SELECT status FROM stories") == [("needs-review",)]


def test_a_place_memorial_by_its_theme_only_has_no_memorial_verification() -> None:
    """AC-WRITE-23"""
    set_places(*plaques(1))
    write("--lang", "fr")
    write_output("w1-fr-1", [story(KEY, themes=["war-and-resistance"])])
    write()
    answer("v1-fr-1")

    write()

    assert inputs() == {}
    assert query("SELECT status FROM stories") == [("verified",)]


def test_incomplete_memorial_judgments_cost_no_attempt() -> None:
    """AC-WRITE-17"""
    start_memorial()
    answer("v1-fr-1")
    write()
    write_output("m1-fr-1", [{"key": MEMORIAL, "judgments": [{"index": 0}]}])

    write()

    assert list(inputs()) == ["m1-fr-2"]
    assert query("SELECT status, memorial_judgments FROM attempts") == [(None, None)]
