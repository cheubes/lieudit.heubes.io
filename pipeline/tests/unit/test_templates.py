import pytest

from lieudit_pipeline.build import templates
from lieudit_pipeline.build.templates import NAMESAKE_LABELS, namesake_fact, wikidata_fact
from lieudit_pipeline.models import FactKind
from lieudit_pipeline.sources.wikidata import NAMESAKE_PROPERTIES


@pytest.mark.parametrize(
    ("century", "date"),
    [
        ("18e siècle", "17XX"),
        ("4e quart 18e siècle", "17XX"),
        ("1ère moitié 1er siècle", "00XX"),
        ("limite 15e siècle 16e siècle", None),
        ("Moyen Age", None),
    ],
)
def test_century_of_a_campaign(century: str, date: str | None) -> None:
    [fact] = templates.construction_campaigns("Campagne", century)
    assert (fact.text, fact.date, fact.narrative) == (f"Campagne : {century}", date, False)


def test_construction_dates_are_years_only_when_they_are_one() -> None:
    facts = list(templates.construction_dates("1650;1701-1704"))
    assert [(fact.text, fact.date) for fact in facts] == [
        ("Date de construction : 1650", "1650"),
        ("Date de construction : 1701-1704", None),
    ]


def test_protections_give_one_dated_fact_per_status() -> None:
    facts = list(
        templates.protections("1862 : classé MH;1930/01/01:inscrit MH partiellement;sans date")
    )
    assert [(fact.text, fact.date) for fact in facts] == [
        ("Classé monument historique en 1862", "1862"),
        ("Inscrit partiellement monument historique le 1er janvier 1930", "1930-01-01"),
    ]


def test_street_templates() -> None:
    [decree] = templates.naming_decree("1907-06-24")
    assert (decree.text, decree.date) == ("Dénomination par arrêté du 24 juin 1907", "1907-06-24")
    assert list(templates.naming_decree(None)) == []

    [size] = templates.street_size(26, 2.5)
    assert size.text == "Longueur : 26 m ; largeur : 2,5 m"
    assert list(templates.street_size(26, None)) == []


@pytest.mark.parametrize(
    ("time", "precision", "text", "date"),
    [
        ("1889-03-31T00:00:00Z", "11", "31 mars 1889", "1889-03-31"),
        ("1889-03-01T00:00:00Z", "10", "mars 1889", "1889-03"),
        ("1889-01-01T00:00:00Z", "9", "1889", "1889"),
        ("1880-01-01T00:00:00Z", "8", "années 1880", "188X"),
        ("1701-01-01T00:00:00Z", "7", "XVIIIe siècle", "17XX"),
        ("1800-01-01T00:00:00Z", "7", "XVIIIe siècle", "17XX"),
        ("0050-01-01T00:00:00Z", "7", "Ier siècle", "00XX"),
    ],
)
def test_wikidata_dates_are_as_precise_as_their_source(
    time: str, precision: str, text: str, date: str
) -> None:
    fact = wikidata_fact("P571", {"time": time, "precision": precision})
    assert fact is not None
    assert (fact.text, fact.date) == (f"Création ou construction : {text}", date)


@pytest.mark.parametrize(
    "statement",
    [
        {"time": "1000-01-01T00:00:00Z", "precision": "6"},
        {"time": "-0050-01-01T00:00:00Z", "precision": "9"},
        {"time": "http://www.wikidata.org/.well-known/genid/0", "precision": "9"},
    ],
    ids=["millennium", "before-christ", "unknown"],
)
def test_wikidata_dates_without_a_usable_year_give_no_fact(statement: dict[str, str]) -> None:
    assert wikidata_fact("P571", statement) is None


@pytest.mark.parametrize(
    ("property_id", "statement", "text"),
    [
        ("P84", {"label": "Anselme Dupont"}, "Architecte : Anselme Dupont"),
        ("P149", {"label": "baroque"}, "Style : baroque"),
        ("P793", {"label": "incendie"}, "Événement : incendie"),
        (
            "P793",
            {"label": "incendie", "time": "1871-05-01T00:00:00Z", "precision": "10"},
            "Événement : incendie (mai 1871)",
        ),
        (
            "P551",
            {"label": "Zélie", "start": "1850-01-01T00:00:00Z", "end": "1860-01-01T00:00:00Z"},
            "Y a résidé : Zélie (de 1850 à 1860)",
        ),
        (
            "P551",
            {"label": "Zélie", "start": "1850-01-01T00:00:00Z"},
            "Y a résidé : Zélie (à partir de 1850)",
        ),
        (
            "P127",
            {"label": "Zélie", "human": "true", "end": "1860-01-01T00:00:00Z"},
            "Propriétaire : Zélie (jusqu'en 1860)",
        ),
    ],
)
def test_wikidata_values(property_id: str, statement: dict[str, str], text: str) -> None:
    fact = wikidata_fact(property_id, statement)
    assert fact is not None
    assert fact.text == text


def test_wikidata_value_without_a_label_gives_no_fact() -> None:
    assert wikidata_fact("P84", {"value": "Q1"}) is None


def test_every_property_needs_a_template() -> None:
    with pytest.raises(ValueError, match="P1"):
        wikidata_fact("P1", {"label": "?"})


OCCUPATION = {
    "label": "horloger ou horlogère",
    "female_label": "horlogère",
    "male_label": "horloger",
}


@pytest.mark.parametrize(
    ("property_id", "statement", "person", "text"),
    [
        (
            "P569",
            {"time": "1850-03-01T00:00:00Z", "precision": "11", "label": "Besançon"},
            "Zélie Martin",
            "Naissance de Zélie Martin : 1er mars 1850, Besançon",
        ),
        ("P570", {"label": "Besançon"}, "Zélie Martin", "Décès de Zélie Martin : Besançon"),
        ("P106", {"label": "horloger"}, "Anselme Dupont", "Activité d'Anselme Dupont : horloger"),
        (
            "P166",
            {"label": "médaille d'or", "time": "1900-01-01T00:00:00Z", "precision": "9"},
            "Zélie Martin",
            "Distinction de Zélie Martin : médaille d'or (1900)",
        ),
        (
            "P39",
            {"label": "maire", "start": "1900-01-01T00:00:00Z", "end": "1904-01-01T00:00:00Z"},
            "Émile Roux",
            "Fonction d'Émile Roux : maire (de 1900 à 1904)",
        ),
        (
            "P737",
            {"label": "Zélie Martin"},
            "Émile Roux",
            "Influence reçue par Émile Roux : Zélie Martin",
        ),
        ("P802", {"label": "Émile Roux"}, "Zélie Martin", "Élève de Zélie Martin : Émile Roux"),
    ],
)
def test_namesake_facts_name_their_person(
    property_id: str, statement: dict[str, str], person: str, text: str
) -> None:
    """AC-PIPE-18"""
    fact = namesake_fact(property_id, statement, person, gender=None)
    assert fact is not None
    assert (fact.kind, fact.text, fact.narrative) == (FactKind.NAMESAKE, text, True)


@pytest.mark.parametrize(
    ("property_id", "statement", "gender", "value"),
    [
        ("P106", OCCUPATION, "female", "horlogère"),
        ("P106", OCCUPATION, "male", "horloger"),
        ("P39", {"label": "maire", "female_label": "mairesse"}, "female", "mairesse"),
        ("P106", {"label": "horloger ou horlogère"}, "male", "horloger ou horlogère"),
        ("P106", OCCUPATION, None, "horloger ou horlogère"),
        (
            "P463",
            {"label": "Société des horlogers", "female_label": "?"},
            "female",
            "Société des horlogers",
        ),
    ],
)
def test_occupations_take_the_form_of_the_gender_of_the_person(
    property_id: str, statement: dict[str, str], gender: str | None, value: str
) -> None:
    """AC-PIPE-19"""
    fact = namesake_fact(property_id, statement, "Zélie Martin", gender)
    assert fact is not None
    assert fact.text.endswith(f" : {value}")


@pytest.mark.parametrize(
    ("property_id", "statement"),
    [
        ("P569", {"time": "http://www.wikidata.org/.well-known/genid/0", "precision": "9"}),
        ("P106", {}),
    ],
)
def test_namesake_statement_without_a_value_gives_no_fact(
    property_id: str, statement: dict[str, str]
) -> None:
    assert namesake_fact(property_id, statement, "Zélie Martin", gender="female") is None


def test_every_namesake_property_has_a_template() -> None:
    assert {
        name.removeprefix("namesake_") for name in NAMESAKE_PROPERTIES
    } == NAMESAKE_LABELS.keys()
    with pytest.raises(ValueError, match="P1"):
        namesake_fact("P1", {"label": "?"}, "Zélie Martin", gender="female")
