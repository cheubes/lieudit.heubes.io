import pytest

from lieudit_pipeline.build import templates
from lieudit_pipeline.build.templates import wikidata_fact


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
