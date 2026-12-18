import json
from pathlib import Path

import duckdb
import pytest
from fakes import FakeWeb
from records import (
    RETRIEVED_AT,
    build,
    former_street,
    item,
    monument,
    namesake,
    only_place,
    plaque,
    reasons,
    square,
    street,
    texts,
)

from lieudit_pipeline import cli, config
from lieudit_pipeline.build.memorial import is_memorial
from lieudit_pipeline.build.normalize import place_name, read_validated_persons
from lieudit_pipeline.build.text import fold
from lieudit_pipeline.fetch import fetch_sources
from lieudit_pipeline.models import FactKind, PlaceKind, Theme
from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.base import SourceRecord
from lieudit_pipeline.sources.wikidata import ENTITY_PREFIX, WikidataAdapter

LONG_NOTE = "Une très vieille maison de ce quartier imaginaire. " * 4


@pytest.fixture
def data_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A data directory where the synthetic extracts have just been fetched."""
    monkeypatch.setitem(ADAPTERS, "wikidata", WikidataAdapter(0, 0))
    config.RAW_DIRECTORY.mkdir(parents=True)
    assert fetch_sources(ADAPTERS.values(), FakeWeb().client(), config.RAW_DIRECTORY) == []
    return tmp_path


def query(sql: str) -> list[tuple[object, ...]]:
    with duckdb.connect(config.DATABASE_PATH, read_only=True) as connection:
        return connection.execute(sql).fetchall()


def test_command_builds_places_and_facts_from_every_source(
    data_directory: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-PIPE-03"""
    assert cli.main(["build"]) == 0

    assert query("SELECT id, kind, name, district FROM places ORDER BY id") == [
        ("mh-pa99000001", "monument", "Hôtel de la Girafe", "paris-05"),
        ("plaque-9001", "plaque", "Zélie Martin", "paris-05"),
        ("street-9101", "street", "Rue Imaginaire", "paris-05"),
    ]
    assert query("SELECT count(*) FROM places WHERE lat IS NULL OR lon IS NULL") == [(0,)]
    assert query("SELECT DISTINCT source_id FROM facts ORDER BY 1") == [
        ("merimee",),
        ("paris-plaques",),
        ("paris-streets",),
        ("paris-streets-former",),
        ("wikidata",),
    ]
    assert query(
        "SELECT count(*) FROM facts LEFT JOIN records ON facts.source_id = records.source_id "
        "AND facts.source_record_id = records.record_id WHERE records.record_id IS NULL"
    ) == [(0,)]
    assert query("SELECT source_url FROM facts WHERE id = 'mh-pa99000001/merimee/1'") == [
        ("https://pop.culture.gouv.fr/notice/merimee/PA99000001",)
    ]
    assert "monument" in capsys.readouterr().out


def test_order_of_the_wikidata_answers_changes_no_fact(data_directory: Path) -> None:
    """AC-PIPE-20"""
    answers = list((config.RAW_DIRECTORY / "wikidata").glob("*/*.json"))
    # A second architect, so that the order of the answer has something to number.
    [architects] = [path for path in answers if path.name == "P84.json"]
    answer = json.loads(architects.read_bytes())
    [first] = answer["results"]["bindings"]
    second = first | {"value": {"type": "uri", "value": f"{ENTITY_PREFIX}Q990012"}}
    answer["results"]["bindings"].append(second)
    architects.write_text(json.dumps(answer), encoding="utf-8")
    cli.main(["build"])
    facts = query("SELECT id, text FROM facts ORDER BY id")
    assert ("mh-pa99000001/wikidata/3", "Architecte : Zélie Martin") in facts
    for path in answers:
        answer = json.loads(path.read_bytes())
        answer["results"]["bindings"].reverse()
        path.write_text(json.dumps(answer), encoding="utf-8")

    cli.main(["build"])

    assert query("SELECT id, text FROM facts ORDER BY id") == facts


def test_building_twice_gives_the_same_tables(data_directory: Path) -> None:
    cli.main(["build"])
    tables = {name: query(f"SELECT * FROM {name}") for name in ("places", "facts", "dropped")}

    cli.main(["build"])

    assert {name: query(f"SELECT * FROM {name}") for name in tables} == tables


def test_command_needs_every_source(
    data_directory: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = config.RAW_DIRECTORY / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    del manifest["wikidata"]
    path.write_text(json.dumps(manifest), encoding="utf-8")

    assert cli.main(["build"]) == 1
    assert capsys.readouterr().err == "lieudit build: run lieudit fetch first for wikidata\n"
    assert not config.DATABASE_PATH.exists()


def test_excluded_place_is_not_eligible(data_directory: Path) -> None:
    """AC-PIPE-08"""
    cli.main(["build"])
    assert query("SELECT eligible FROM places WHERE id = 'street-9101'") == [(False,)]

    place = plaque(retranscription=LONG_NOTE)
    assert only_place(build(place)).eligible
    assert not only_place(build(place, excluded=frozenset({"plaque-9001"}))).eligible


def test_command_reads_the_exclusions(
    data_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-PIPE-08"""
    monkeypatch.setattr(config, "MINIMUM_NARRATIVE_CHARACTERS", 1)
    config.EXCLUSIONS_PATH.parent.mkdir()
    config.EXCLUSIONS_PATH.write_text(
        '- place_id: plaque-9001\n  reason: "Asked by a relative"\n  date: 2030-01-01\n',
        encoding="utf-8",
    )

    cli.main(["build"])

    assert query("SELECT id FROM places WHERE NOT eligible") == [("plaque-9001",)]


@pytest.mark.parametrize(
    ("source", "name"),
    [
        ("Ecole rue Imaginaire", "École rue Imaginaire"),
        ("Ancienne Eglise Saint-Etienne", "Ancienne Église Saint-Étienne"),
        ("Girafe (La)", "La Girafe"),
        ("Hôtel (L')", "L'Hôtel"),
        ("Institut / des Girafes", "Institut des Girafes"),
        ("Zélie Martin / Anselme Dupont", "Zélie Martin / Anselme Dupont"),
        ("Hôtel Eugène (ancien)", "Hôtel Eugène (ancien)"),
    ],
)
def test_place_name_follows_french_typography(source: str, name: str) -> None:
    """AC-PIPE-22"""
    assert place_name(source) == name


def test_names_of_monuments_and_plaques_follow_french_typography() -> None:
    """AC-PIPE-22"""
    result = build(
        monument("PA99", Titre_editorial_de_la_notice="Girafe (La)"),
        plaque(titre="Ecole rue Imaginaire"),
    )

    assert [place.name for place in result.places] == ["La Girafe", "École rue Imaginaire"]
    assert "Ecole rue Imaginaire" in texts(result.facts, FactKind.NAME)


def test_command_reads_the_name_corrections(data_directory: Path) -> None:
    """AC-PIPE-22"""
    config.CORRECTIONS_PATH.parent.mkdir()
    config.CORRECTIONS_PATH.write_text(
        "- place_id: plaque-9001\n  name: Zélie Martine\n  reason: Synthetic\n  date: 2030-01-01\n",
        encoding="utf-8",
    )

    cli.main(["build"])

    assert query("SELECT name FROM places WHERE id = 'plaque-9001'") == [("Zélie Martine",)]


def test_monument_and_its_wikidata_item_are_one_place() -> None:
    """AC-PIPE-04"""
    result = build(
        monument("PA99", Auteur_de_l_edifice="DUPONT Anselme (architecte)"),
        item("Q99", references=["PA99"], statements={"P149": [{"label": "baroque"}]}),
    )

    assert only_place(result).sources == ("merimee", "wikidata")
    assert {"Auteur : DUPONT Anselme (architecte)", "Style : baroque"} <= set(texts(result.facts))


def test_item_of_an_unknown_monument_is_dropped() -> None:
    """AC-PIPE-04"""
    result = build(monument("PA99"), item("Q98", references=["PA01"]))

    assert only_place(result).sources == ("merimee",)
    assert reasons(result) == {"Q98": "no monument has its Mérimée reference"}


def test_each_sentence_is_a_fact_with_its_source_record() -> None:
    """AC-PIPE-06"""
    result = build(monument("PA99", Historique="Bâti vers 52 av. J.-C. par Labienus. Puis vendu."))

    history = [fact for fact in result.facts if fact.kind == FactKind.HISTORY]
    assert texts(history) == ["Bâti vers 52 av. J.-C. par Labienus.", "Puis vendu."]
    assert {fact.source_record_id for fact in history} == {"PA99"}
    assert {fact.retrieved_at for fact in history} == {RETRIEVED_AT}
    assert [fact.id for fact in result.facts] == [
        f"mh-pa99/merimee/{number}" for number in range(1, len(result.facts) + 1)
    ]


def test_pound_sign_between_the_paragraphs_of_a_merimee_note_leaves_no_trace() -> None:
    """AC-PIPE-21"""
    result = build(
        monument(
            Historique="Bâti en 1650. £Puis vendu. £",
            Description_de_l_edifice="Une cour. £ Un puits.",
        )
    )

    assert texts(result.facts, "history") == ["Bâti en 1650.", "Puis vendu."]
    assert texts(result.facts, "description") == ["Une cour.", "Un puits."]


def test_eligibility_counts_narrative_facts_only() -> None:
    """AC-PIPE-07"""
    long_protection = "Les façades et les toitures sur la rue et sur la cour. " * 5
    thin = monument(Historique="Bâti en 1650.", Precision_de_la_protection=long_protection)
    rich = monument(Historique="Une cour, " * 30)

    assert not only_place(build(thin)).eligible
    assert only_place(build(rich)).eligible


def test_eligibility_starts_at_the_threshold() -> None:
    """AC-PIPE-07"""
    assert only_place(build(plaque(retranscription="x" * 200))).eligible
    assert not only_place(build(plaque(retranscription="x" * 199))).eligible


def test_repeated_sentence_counts_once() -> None:
    result = build(monument(Historique="Bâti en 1650. Bâti en 1650."))

    assert texts(result.facts, "history") == ["Bâti en 1650."]


def test_sentence_about_a_technical_code_is_not_narrative() -> None:
    result = build(street(historique="Percée en 1900. Dénommée provisoirement voie AM/19."))

    history = [fact for fact in result.facts if fact.kind == FactKind.HISTORY]
    assert [fact.narrative for fact in history] == [True, False]


@pytest.mark.parametrize(
    ("record", "reason"),
    [
        (monument(coordonnees_au_format_WGS84=""), "no coordinates"),
        (monument(coordonnees_au_format_WGS84="48.85,2.20"), "outside Paris"),
        (monument(coordonnees_au_format_WGS84="48.85,2.40"), "outside Paris"),
        (plaque(geo_point_2d=None), "no coordinates"),
        (plaque(geo_point_2d={"lon": 2.35, "lat": 43.3}), "outside Paris"),
        (street(geometry=square(2.40, 48.85, 0.001)), "outside Paris"),
    ],
    ids=["monument", "out-of-bounds", "no-district", "plaque", "far-plaque", "street"],
)
def test_record_without_a_position_in_paris_is_dropped(record: SourceRecord, reason: str) -> None:
    """AC-PIPE-12"""
    result = build(record)

    assert result.places == []
    assert result.facts == []
    assert [dropped.reason for dropped in result.dropped] == [reason]


def test_person_without_a_date_of_death_gives_no_fact() -> None:
    """AC-PIPE-13"""
    people = {
        "P551": [
            {"value": "Q1", "label": "Zélie Martin", "death": "1901-01-01T00:00:00Z"},
            {"value": "Q2", "label": "Voisin Vivant"},
        ],
        "P127": [
            {"value": "Q3", "label": "Propriétaire Vivant", "human": "true"},
            {"value": "Q4", "label": "Une société", "human": "false"},
        ],
    }
    result = build(street(), item("Q99", statements=people))

    written = texts(result.facts)
    assert {"Y a résidé : Zélie Martin", "Propriétaire : Une société"} <= set(written)
    assert not any("Vivant" in text for text in written)
    assert [dropped.reason for dropped in result.dropped] == [
        "person without a date of death: Q2, P551",
        "person without a date of death: Q3, P127",
    ]


def test_resident_that_is_not_a_human_gives_no_fact() -> None:
    """AC-PIPE-23"""
    death = "1901-01-01T00:00:00Z"
    residents = {
        "P551": [
            {"value": "Q1", "label": "Zélie Martin", "human": "true", "death": death},
            {"value": "Q2", "label": "Une girafe", "human": "false", "death": death},
            {"value": "Q3", "label": "Un ours", "human": "false"},
        ],
    }
    result = build(street(), item("Q99", statements=residents))

    assert "Y a résidé : Zélie Martin" in texts(result.facts)
    assert not any("girafe" in text or "ours" in text for text in texts(result.facts))
    assert [dropped.reason for dropped in result.dropped] == [
        "not a human: Q2, P551",
        "not a human: Q3, P551",
    ]


def test_person_of_merimee_needs_the_validation_of_the_maintainer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-PIPE-17"""
    validated = {("PA99", "MARTIN Zélie (peintre)"), ("PA99", "DUPONT Anselme (peintre)")}
    monkeypatch.setattr("lieudit_pipeline.build.normalize.VALIDATED", validated)
    persons = "MARTIN Zélie (peintre) £DUPONT Anselme (peintre);Nouveau Venu (habitant célèbre)"

    result = build(monument("PA99", Personnes_liees_a_l_edifice=persons))

    assert texts(result.facts, "person") == [
        "Personne liée à l'édifice : MARTIN Zélie (peintre)",
        "Personne liée à l'édifice : DUPONT Anselme (peintre)",
    ]
    assert reasons(result) == {"PA99": "person not validated: Nouveau Venu (habitant célèbre)"}


def test_person_validated_for_one_monument_is_not_for_another(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-PIPE-17"""
    validated = {("PA99", "MARTIN Zélie")}
    monkeypatch.setattr("lieudit_pipeline.build.normalize.VALIDATED", validated)

    result = build(monument("PA98", Personnes_liees_a_l_edifice="MARTIN Zélie"))

    assert texts(result.facts, "person") == []


def test_validated_persons_are_read_by_record() -> None:
    persons = read_validated_persons()

    assert persons
    assert all(record_id.startswith("PA") and person for record_id, person in persons)


@pytest.mark.parametrize(
    "record",
    [
        plaque(periode_1="Seconde Guerre mondiale"),
        plaque(periode_2="Libération de Paris"),
        plaque(objet_2="les victimes du terrorisme"),
        plaque(retranscription="FUSILLÉ PAR LES NAZIS"),
        plaque(retranscription="ZÉLIE MARTIN / MORTE POUR LA FRANCE"),
        street(orig="Zélie Martin (1900-1944), résistante, morte en déportation."),
        monument(Historique="Les déportés y furent accueillis en 1945."),
    ],
)
def test_memorial_places(record: SourceRecord) -> None:
    """AC-PIPE-14"""
    assert only_place(build(record)).memorial


@pytest.mark.parametrize(
    "record",
    [
        plaque(retranscription="ZÉLIE MARTIN / EST MORTE DANS CETTE MAISON / EN 1901"),
        plaque(periode_1="Ancien Régime", objet_1="les artistes (beaux-arts)"),
        street(typo_min="rue des Martyrs", historique="Des travaux exécutés en 1860."),
        monument(Historique="La cour a un escalier déporté."),
    ],
)
def test_places_that_are_not_memorial(record: SourceRecord) -> None:
    """AC-PIPE-14"""
    assert not only_place(build(record)).memorial


def test_theme_makes_a_place_memorial() -> None:
    """AC-PIPE-14"""
    facts = build(monument()).facts

    assert is_memorial(facts, [Theme.WAR_AND_RESISTANCE])
    assert not is_memorial(facts, [Theme.ARCHITECTURE])


def test_wikidata_street_joins_the_street_with_its_name_nearby() -> None:
    """AC-PIPE-15"""
    architect = {"P84": [{"label": "Anselme Dupont"}]}
    result = build(
        street("1", typo_min="rue de l'Œillet"),
        # About 73 m east of the footprint.
        item("Q99", label="Rue de l'Oeillet (Paris)", point=(2.352, 48.8505), statements=architect),
    )

    assert only_place(result).sources == ("paris-streets", "wikidata")
    assert "Architecte : Anselme Dupont" in texts(result.facts)


def test_wikidata_street_joins_the_nearest_of_two_homonyms() -> None:
    """AC-PIPE-15"""
    result = build(
        street("1", geometry=square(2.341, 48.841, 0.001)),
        street("2", geometry=square(2.35, 48.85, 0.001)),
        item("Q99", statements={"P84": [{"label": "Anselme Dupont"}]}),
    )

    assert {place.id: "wikidata" in place.sources for place in result.places} == {
        "street-1": False,
        "street-2": True,
    }


@pytest.mark.parametrize(
    ("record", "reason"),
    [
        (item("Q98", point=(2.3525, 48.8505)), "the street with its name is too far"),
        (item("Q98", label="rue Ailleurs"), "no current street has its name"),
    ],
)
def test_other_wikidata_streets_are_dropped(record: SourceRecord, reason: str) -> None:
    """AC-PIPE-15"""
    result = build(street(), record)

    assert only_place(result).sources == ("paris-streets",)
    assert reasons(result) == {"Q98": reason}


def test_wikidata_origin_of_a_name_only_fills_a_gap() -> None:
    named_after = {"P138": [{"label": "Zélie Martin"}]}

    known = build(street(orig="Zélie Martin, horlogère."), item(statements=named_after))
    unknown = build(street(), item(statements=named_after))

    assert texts(known.facts, "name-origin") == ["Zélie Martin, horlogère."]
    assert texts(unknown.facts, "name-origin") == ["Nommé d'après : Zélie Martin"]


def test_wikidata_end_date_is_read_for_streets_only() -> None:
    ended = {"P576": [{"time": "1978-01-01T00:00:00Z", "precision": "9"}]}
    result = build(
        monument("PA99"), street(), item("Q1", references=["PA99"], statements=ended),
        item("Q2", statements=ended),
    )  # fmt: skip

    assert [fact.place_id for fact in result.facts if fact.kind == FactKind.DEMOLITION] == [
        "street-9101"
    ]


def test_former_name_joins_the_current_street() -> None:
    result = build(
        street(),
        former_street("rue des Essais", "Dénommée rue Imaginaire par arrêté du 3 mai 1900.", "1"),
        former_street("rue du Banc", "Actuellement partie de la rue Imaginaire.", "2"),
    )

    assert texts(result.facts, "former-name") == [
        "Ancien nom : rue des Essais. Dénommée rue Imaginaire par arrêté du 3 mai 1900.",
        "Ancien nom : rue du Banc. Actuellement partie de la rue Imaginaire.",
    ]


@pytest.mark.parametrize(
    ("name", "note", "reason"),
    [
        ("voie AM/19", "Dénommée rue Imaginaire par arrêté.", "technical code, not a name"),
        ("rue du Banc", "Supprimée.", "no current street"),
        (
            "rue Coupe Gueule",
            "Supprimée. Elle donnait rue des Essais (Actuellement rue Imaginaire).",
            "no current street",
        ),
    ],
    ids=["code", "vanished", "neighbor"],
)
def test_former_name_of_no_current_street_is_dropped(name: str, note: str, reason: str) -> None:
    result = build(street(), former_street(name, note))

    assert texts(result.facts, "former-name") == []
    assert reasons(result) == {"9201": reason}


def test_former_name_of_two_homonyms_is_dropped() -> None:
    homonyms = [street("1"), street("2", geometry=square(2.341, 48.841, 0.001))]
    result = build(*homonyms, former_street("rue du Banc", "Actuellement rue Imaginaire."))

    assert reasons(result) == {"9201": "several current streets have this name"}


def test_generic_monument_is_named_by_its_address() -> None:
    address = {"Adresse_forme_editoriale": "3 rue Imaginaire ; 5 rue Autre"}

    generic = build(monument(Titre_editorial_de_la_notice="Ancienne boulangerie", **address))
    named = build(monument(Titre_editorial_de_la_notice="Hôtel de la Girafe", **address))

    assert only_place(generic).name == "Ancienne boulangerie, 3 rue Imaginaire"
    assert only_place(named).name == "Hôtel de la Girafe"


def test_plaques_that_share_an_index_get_distinct_and_stable_identifiers() -> None:
    records = [
        plaque("1", retranscription="À NOS ÉLÈVES", adresse="3 RUE A"),
        plaque("1", retranscription="À NOS ÉLÈVES", adresse="5 RUE B"),
        plaque("2"),
    ]

    identifiers = [place.id for place in build(*records).places]

    assert identifiers == ["plaque-1-31ddafb6", "plaque-1-dc9742d7", "plaque-2"]
    assert [place.id for place in build(*reversed(records)).places] == identifiers


def test_plaque_name_and_inscription() -> None:
    result = build(
        plaque(
            titre=None,
            personnalite="Zélie Martin",
            retranscription='ICI VÉCUT/ZÉLIE MARTIN│""HORLOGÈRE""| LE 15/12/41',
        )
    )

    assert only_place(result).name == "Zélie Martin"
    assert texts(result.facts, "inscription") == [
        'ICI VÉCUT / ZÉLIE MARTIN / "HORLOGÈRE" / LE 15/12/41'
    ]
    assert texts(result.facts, "person") == []
    assert reasons(build(plaque(titre=None))) == {"9001": "no title and no person"}


def test_street_is_placed_inside_its_footprint() -> None:
    corner = [[2.35, 48.85], [2.353, 48.85], [2.353, 48.8502], [2.3502, 48.8502]]
    ring = [*corner, [2.3502, 48.853], [2.35, 48.853], [2.35, 48.85]]
    place = only_place(build(street(geometry={"type": "Polygon", "coordinates": [ring]})))

    assert place.kind == PlaceKind.STREET
    assert 2.35 <= place.lon <= 2.353
    assert 48.85 <= place.lat <= 48.853
    assert place.lon <= 2.3502 or place.lat <= 48.8502


def test_street_identifier_used_twice_is_dropped() -> None:
    result = build(street("1", typo_min="rue A"), street("1", typo_min="rue B"))

    assert only_place(result).name == "Rue A"
    assert reasons(result) == {"1": "identifier already used"}


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("L'Hôtel d\u2019Œuvre", "l hotel d oeuvre"),
        ("C\x92est ici", "c est ici"),
        ("n°3, 1810\u20131839", "n 3 1810 1839"),
        ("E\u0301cole", "ecole"),
    ],
)
def test_punctuation_separates_words(text: str, words: str) -> None:
    assert fold(text) == words


BIOGRAPHY = {
    "P569": [{"time": "1850-03-01T00:00:00Z", "precision": "11", "label": "Besançon"}],
    "P106": [
        {"label": "horloger ou horlogère", "female_label": "horlogère", "male_label": "horloger"}
    ],
}


def test_namesakes_of_a_street_give_facts_of_their_own() -> None:
    """AC-PIPE-18, AC-PIPE-19"""
    named_after = {"P138": [{"label": "Zélie Martin"}, {"label": "tilleul"}]}
    result = build(
        street(orig="Zélie Martin, horlogère."),
        item(statements=named_after, namesakes=["Q98"]),
        namesake("Q98", statements=BIOGRAPHY),
    )

    facts = [fact for fact in result.facts if fact.kind == FactKind.NAMESAKE]
    assert [(fact.text, fact.date, fact.narrative) for fact in facts] == [
        ("Naissance de Zélie Martin : 1er mars 1850, Besançon", "1850-03-01", True),
        ("Activité de Zélie Martin : horlogère", None, True),
    ]
    assert {(fact.source_record_id, fact.source_url) for fact in facts} == {
        ("Q98", "https://www.wikidata.org/wiki/Q98")
    }
    assert texts(result.facts, "name-origin") == ["Zélie Martin, horlogère."]
    assert result.dropped == []


def test_each_namesake_of_a_street_has_its_facts() -> None:
    """AC-PIPE-18, AC-PIPE-19"""
    result = build(
        street(typo_min="place Zélie et Émile Martin"),
        item(label="place Zélie et Émile Martin", namesakes=["Q97", "Q98"]),
        namesake("Q97", label="Émile Martin", gender="male", statements=BIOGRAPHY),
        namesake("Q98", statements=BIOGRAPHY),
    )

    assert texts(result.facts, "namesake") == [
        "Naissance d'Émile Martin : 1er mars 1850, Besançon",
        "Activité d'Émile Martin : horloger",
        "Naissance de Zélie Martin : 1er mars 1850, Besançon",
        "Activité de Zélie Martin : horlogère",
    ]


def test_namesakes_of_other_items_give_no_fact() -> None:
    """AC-PIPE-18"""
    result = build(
        monument("PA99"),
        street(),
        item("Q1", references=["PA99"], namesakes=["Q98"]),
        item("Q2", label="rue Ailleurs", namesakes=["Q98"]),
        namesake("Q98", statements=BIOGRAPHY),
    )

    assert texts(result.facts, "namesake") == []
    assert reasons(result) == {
        "Q2": "no current street has its name",
        "Q98": "no street is named after this person",
    }
