import json
from pathlib import Path

import pytest
from agents_at_work import (
    DISTRICT,
    age_runs,
    answer,
    complete_run,
    inputs,
    keys,
    plaques,
    set_places,
    story,
    write,
    write_output,
)
from records import DISTRICT as DISTRICT_RECORD
from records import plaque, square

from lieudit_pipeline import cli, config
from lieudit_pipeline.export import english_suffix, make_slug
from lieudit_pipeline.sources.base import SourceRecord

TWO = ("plaque-9000", "plaque-9001")


def export(district: str = DISTRICT) -> int:
    return cli.main(["export", "--district", district])


def accept(*place_ids: str) -> None:
    """The maintainer draws both samples and finds nothing wrong."""
    for language in ("fr", "en"):
        cli.main(["review", "--district", DISTRICT, "--lang", language])
        for place_id in place_ids:
            record(f"{place_id}--{language}")


def draw_sample_of(place_id: str, language: str) -> None:
    """Draws samples of one story until it is the one of this place."""
    for seed in range(1, 50):
        options = ["--lang", language, "--seed", str(seed)]
        cli.main(["review", "--district", DISTRICT, *options])
        path = config.REVIEWS_DIRECTORY / f"{DISTRICT}-{language}.md"
        if f"{place_id}--{language}" in path.read_text(encoding="utf-8"):
            return


def record(key: str, *error: str) -> None:
    verdict = ["--verdict", "error", "--sentences", *error] if error else ["--verdict", "ok"]
    assert cli.main(["review", "--record", key, "--interest", "2", *verdict]) == 0


def published(name: str) -> list[dict[str, object]]:
    path = config.PUBLISHED_DIRECTORY / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def ids(name: str = "places.jsonl", field: str = "id") -> list[object]:
    return [row[field] for row in published(name)]


def document(name: str) -> dict[str, object]:
    content = json.loads((config.PUBLISHED_DIRECTORY / name).read_text(encoding="utf-8"))
    assert isinstance(content, dict)
    return content


def move_to_another_district(place_id: str) -> None:
    """Makes a published place one that another export has written."""
    rows = [
        row | ({"district": "paris-06"} if row["id"] == place_id else {})
        for row in published("places.jsonl")
    ]
    lines = "".join(json.dumps(row) + "\n" for row in rows)
    (config.PUBLISHED_DIRECTORY / "places.jsonl").write_text(lines, encoding="utf-8")


def contents() -> dict[Path, bytes]:
    return {
        path: path.read_bytes() for path in config.PUBLISHED_DIRECTORY.rglob("*") if path.is_file()
    }


def test_the_same_inputs_give_the_same_files() -> None:
    """AC-PIPE-09"""
    set_places(*plaques(12))
    complete_run()
    accept(*(f"plaque-{9000 + n}" for n in range(12)))

    assert export() == 0
    first = contents()
    assert export() == 0

    assert contents() == first
    assert ids() == sorted(map(str, ids()))
    assert ids("stories.jsonl", "lang")[:2] == ["en", "fr"]
    assert not list(config.PUBLISHED_DIRECTORY.glob("*.partial"))


def test_a_slug_never_changes() -> None:
    """AC-PIPE-10"""
    set_places(*plaques(1))
    complete_run()
    accept("plaque-9000")
    export()
    slug = document("slugs.json")["plaque-9000"]
    age_runs()

    renamed = plaque("9000", titre="Zélie Durand", retranscription="ICI VÉCUT ZÉLIE MARTIN. " * 12)
    set_places(renamed)
    complete_run()
    accept("plaque-9000")
    assert export() == 0

    assert published("places.jsonl")[0]["name"] == "Zélie Durand"
    assert document("slugs.json") == {"plaque-9000": slug}


@pytest.mark.parametrize(
    ("name", "place_id", "slug"),
    [
        ("Hôtel de la Girafe", "mh-pa99", "hotel-de-la-girafe-pa99"),
        ("Rue de l'Œuf", "street-12", "rue-de-l-oeuf-12"),
        ("!", "plaque-7", "7"),
    ],
)
def test_a_slug_holds_the_name_and_the_identifier(name: str, place_id: str, slug: str) -> None:
    assert make_slug(name, place_id) == slug


def test_a_long_slug_is_cut_at_a_word() -> None:
    assert make_slug("maison " * 20, "plaque-7") == "-".join(["maison"] * 8) + "-7"


def test_the_licenses_and_the_sources_are_published_with_the_data() -> None:
    """AC-PIPE-11"""
    set_places(*plaques(1))
    complete_run()
    accept("plaque-9000")

    export()

    attribution = (config.PUBLISHED_DIRECTORY / "ATTRIBUTION.md").read_text(encoding="utf-8")
    license_ = (config.PUBLISHED_DIRECTORY / "LICENSE-DATA.md").read_text(encoding="utf-8")
    sources = {row["source_id"] for row in published("facts.jsonl")}
    assert sources == {"paris-plaques"}
    [row] = [line for line in attribution.splitlines() if "2030-01-02" in line]
    assert "Ville de Paris" in row
    # A source that no published fact uses is not listed.
    assert "Mérimée" not in attribution
    assert "ODbL" in license_
    assert "CC0" in license_


def test_the_other_districts_stay_as_they_are() -> None:
    """AC-PIPE-16"""
    set_places(*plaques(1))
    complete_run()
    accept("plaque-9000")
    export()
    path = config.PUBLISHED_DIRECTORY
    for name, field in (("places.jsonl", "id"), ("facts.jsonl", "place_id")):
        [row, *_] = published(name)
        row |= {field: "plaque-1", "district": "paris-06"}
        row |= {"id": "plaque-1/paris-plaques/1"} if name == "facts.jsonl" else {}
        (path / name).write_text(json.dumps(row) + "\n", encoding="utf-8")
    other_stories = [row | {"place_id": "plaque-1"} for row in published("stories.jsonl")]
    lines = "".join(json.dumps(row) + "\n" for row in other_stories)
    (path / "stories.jsonl").write_text(lines, encoding="utf-8")
    other_place, other_fact = published("places.jsonl")[0], published("facts.jsonl")[0]

    assert export() == 0

    assert ids() == ["plaque-1", "plaque-9000"]
    assert published("places.jsonl")[0] == other_place
    assert published("facts.jsonl")[0] == other_fact
    assert published("stories.jsonl")[:2] == other_stories


def test_the_places_of_all_the_districts_are_sorted_together() -> None:
    """AC-PIPE-09"""
    set_places(*plaques(2))
    complete_run()
    accept(*TWO)
    export()
    move_to_another_district("plaque-9001")
    set_places(*plaques(1))

    assert export() == 0

    assert ids() == ["plaque-9000", "plaque-9001"]


def test_a_place_that_is_no_longer_eligible_leaves() -> None:
    set_places(*plaques(2))
    complete_run()
    accept(*TWO)
    export()

    set_places(*plaques(1))
    export()

    assert ids() == ["plaque-9000"]
    assert set(ids("facts.jsonl", "place_id")) == {"plaque-9000"}
    assert set(ids("stories.jsonl", "place_id")) == {"plaque-9000"}
    # Its slug stays: the address of a place is never given to another.
    assert "plaque-9001" in document("slugs.json")


def test_an_excluded_place_leaves_whatever_its_district() -> None:
    """AC-PIPE-08"""
    set_places(*plaques(2))
    complete_run()
    accept(*TWO)
    export()
    assert config.EXCLUSIONS_PATH.read_text(encoding="utf-8") == "[]\n"

    config.EXCLUSIONS_PATH.write_text(
        "- place_id: plaque-9001\n  reason: asked by the family\n  date: 2030-01-02\n",
        encoding="utf-8",
    )
    assert export() == 0

    assert ids() == ["plaque-9000"]
    assert "asked by the family" in config.EXCLUSIONS_PATH.read_text(encoding="utf-8")


def test_an_excluded_place_of_another_district_leaves() -> None:
    """AC-PIPE-08"""
    set_places(*plaques(2))
    complete_run()
    accept(*TWO)
    export()
    move_to_another_district("plaque-9001")
    set_places(*plaques(1))
    config.EXCLUSIONS_PATH.write_text(
        "- place_id: plaque-9001\n  reason: asked by the family\n  date: 2030-01-02\n",
        encoding="utf-8",
    )

    assert export() == 0

    assert ids() == ["plaque-9000"]
    assert set(ids("facts.jsonl", "place_id")) == {"plaque-9000"}
    assert set(ids("stories.jsonl", "place_id")) == {"plaque-9000"}


def test_a_place_with_one_language_is_not_published(capsys: pytest.CaptureFixture[str]) -> None:
    """AC-WRITE-10"""
    set_places(*plaques(2))
    cli.main(["write", "--district", DISTRICT, "--lang", "fr"])
    while inputs():
        for batch in inputs():
            answer(batch)
        write()
    age_runs()
    # The English story of the first place only.
    cli.main(["write", "--district", DISTRICT, "--lang", "en", "--limit", "1"])
    while inputs():
        for batch in inputs():
            answer(batch)
        write()
    for language in ("fr", "en"):
        cli.main(["review", "--district", DISTRICT, "--lang", language])
    for key in ("plaque-9000--fr", "plaque-9000--en", "plaque-9001--fr"):
        record(key)

    assert export() == 0

    assert ids() == ["plaque-9000"]
    assert ids("stories.jsonl", "place_id") == ["plaque-9000", "plaque-9000"]
    assert "1  left out: no verified story in both languages" in capsys.readouterr().out


def test_a_published_story_says_where_it_comes_from() -> None:
    """AC-WRITE-11"""
    set_places(*plaques(1))
    complete_run()
    accept("plaque-9000")

    export()

    row = published("stories.jsonl")[0]
    assert row["model"] == config.WRITER_MODEL
    assert row["verifier_model"] == config.VERIFIER_MODEL
    assert row["prompt_version"] == config.WRITER_PROMPT
    assert row["verifier_prompt_version"] == config.VERIFIER_PROMPT
    assert row["status"] == "verified"
    assert row["attempts"] == 1
    assert str(row["generated_at"]).startswith("20")
    assert row["input_hash"]
    assert "run_id" not in row


def test_the_body_keeps_its_paragraphs() -> None:
    set_places(*plaques(1))
    write()
    for batch in inputs():
        [key] = keys(batch)
        text = story(key)["sentences"]
        assert isinstance(text, list)
        half = [{**text[0], "text": f"Zélie Martin {'a vécu ici ' * 7}{word}."} for word in "ab"]
        write_output(batch, [story(key, sentences=half, paragraph_breaks=[1])])
    write()
    for batch in inputs():
        write_output(
            batch,
            [
                {
                    "key": key,
                    "judgments": [
                        {"index": index, "verdict": "supported", "reason": ""}
                        for index in (-1, 0, 1)
                    ],
                }
                for key in keys(batch)
            ],
        )
    write()
    accept("plaque-9000")

    assert export() == 0

    assert " a.\n\nZélie Martin" in str(published("stories.jsonl")[0]["body"])


def test_a_memorial_place_needs_two_accepted_stories(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-WRITE-15"""
    monkeypatch.setattr(config, "REVIEW_SAMPLE_SIZE", 1)
    set_places(*plaques(1), plaque("9100", retranscription="MORT POUR LA FRANCE. " * 12))
    complete_run()
    for language in ("fr", "en"):
        draw_sample_of("plaque-9000", language)
        record(f"plaque-9000--{language}")

    assert export() == 0
    assert "plaque-9100" not in ids()
    assert "memorial place not reviewed in both languages" in capsys.readouterr().out

    record("plaque-9100--fr")
    assert export() == 0
    assert "plaque-9100" not in ids()

    record("plaque-9100--en")
    assert export() == 0
    [row] = [row for row in published("places.jsonl") if row["id"] == "plaque-9100"]
    assert row["memorial"] is True


def test_the_theme_of_a_story_makes_a_place_memorial() -> None:
    set_places(*plaques(1))
    write()
    for batch in inputs():
        write_output(batch, [story(key, themes=["war-and-resistance"]) for key in keys(batch)])
    write()
    for batch in inputs():
        answer(batch)
    write()
    accept("plaque-9000")

    assert export() == 0

    [row] = published("places.jsonl")
    assert row["memorial"] is True
    assert row["themes"] == ["war-and-resistance"]


def test_a_place_takes_war_and_resistance_from_its_english_story() -> None:
    """AC-PIPE-24"""
    themes = {"fr": ["people"], "en": ["architecture", "war-and-resistance"]}
    set_places(*plaques(1))
    write()
    for batch in inputs():
        stories = [story(key, themes=themes[str(key).split("--")[1]]) for key in keys(batch)]
        write_output(batch, stories)
    write()
    for batch in inputs():
        answer(batch)
    write()
    accept("plaque-9000")

    assert export() == 0

    [row] = published("places.jsonl")
    assert row["memorial"] is True
    assert row["themes"] == ["people", "war-and-resistance"]


def test_nothing_is_published_before_the_review(capsys: pytest.CaptureFixture[str]) -> None:
    set_places(*plaques(2))

    assert export() == 1
    complete_run()
    assert export() == 1
    cli.main(["review", "--district", DISTRICT, "--lang", "fr"])
    cli.main(["review", "--district", DISTRICT, "--lang", "en"])
    record("plaque-9000--fr")
    assert export() == 1

    errors = capsys.readouterr().err.splitlines()
    assert errors == [
        "lieudit export: no verified story",
        "lieudit export: no fr sample was drawn for review; no en sample was drawn for review",
        "lieudit export: 1 stories of the fr sample have no verdict; "
        "2 stories of the en sample have no verdict",
    ]
    assert not (config.PUBLISHED_DIRECTORY / "places.jsonl").exists()


def test_too_many_faulty_sentences_forbid_the_publication(
    capsys: pytest.CaptureFixture[str],
) -> None:
    set_places(*plaques(2))
    complete_run()
    accept(*TWO)
    record("plaque-9000--fr", "0")
    age_runs()
    complete_run()
    record("plaque-9000--fr")

    assert export() == 1

    # Written again since, the faulty story still counts among the 10 sentences read.
    assert (
        "1 of the 10 sentences reviewed are faulty (10.0%, 2% at most)" in capsys.readouterr().err
    )


def test_the_districts_are_published_with_their_centers() -> None:
    districts = [
        SourceRecord("paris-districts", "1", {"l_ar": "1er", "geometry": square(2.30, 48.8, 0.02)})
    ]
    set_places(*plaques(1), *districts, DISTRICT_RECORD)
    complete_run()
    accept("plaque-9000")

    export()

    rows = json.loads((config.PUBLISHED_DIRECTORY / "districts.json").read_text(encoding="utf-8"))
    assert [row["id"] for row in rows] == ["paris-01", "paris-05"]
    assert rows[0] == {
        "id": "paris-01",
        "number": 1,
        "name_fr": "1er arrondissement",
        "name_en": "1st arrondissement",
        "centroid": [2.31, 48.81],
    }


@pytest.mark.parametrize(
    ("number", "suffix"), [(1, "st"), (2, "nd"), (3, "rd"), (4, "th"), (11, "th"), (12, "th")]
)
def test_the_english_ordinals(number: int, suffix: str) -> None:
    assert english_suffix(number) == suffix


def test_the_publication_describes_itself() -> None:
    set_places(*plaques(1))
    complete_run()
    accept("plaque-9000")

    export()

    meta = document("meta.json")
    assert meta["updated_at"] == "2030-01-02"
    assert meta["places"] == 1
    assert meta["places_by_kind"] == {"monument": 0, "plaque": 1, "street": 0}
    assert meta["places_by_district"] == {DISTRICT: 1}
    assert meta["models"] == [config.WRITER_MODEL]
    assert meta["prompt_versions"] == [config.VERIFIER_PROMPT, config.WRITER_PROMPT]
