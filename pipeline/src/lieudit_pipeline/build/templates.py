"""One fixed French sentence per structured value. Nothing here comes from a model."""

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from lieudit_pipeline.build.text import normalize_spaces
from lieudit_pipeline.models import FactKind

MONTHS = (
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
)
ROMAN_DIGITS = ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))

PROTECTION = re.compile(
    r"(?P<date>\d{4}(?:/\d{2}/\d{2})?)\s*:?\s*"
    r"(?P<status>inscrit|classé) MH(?P<part> partiellement)?"
)


@dataclass(frozen=True)
class Draft:
    """A fact before it joins a place. `narrative` is what eligibility counts (ADR-0029)."""

    kind: FactKind
    text: str
    date: str | None = None
    narrative: bool = True


def french_date(year: int, month: int | None = None, day: int | None = None) -> str:
    if month is None:
        return str(year)
    if day is None:
        return f"{MONTHS[month - 1]} {year}"
    return f"{'1er' if day == 1 else day} {MONTHS[month - 1]} {year}"


def french_century(century: int) -> str:
    if century == 1:
        return "Ier siècle"
    numeral, rest = "", century
    for value, digits in ROMAN_DIGITS:
        while rest >= value:
            numeral += digits
            rest -= value
    return f"{numeral}e siècle"


def century_date(text: str) -> str | None:
    """EDTF date of a text naming a single century: "4e quart 18e siècle" gives "17XX"."""
    centuries = re.findall(r"(\d{1,2})(?:er|e)? siècle", text)
    return f"{int(centuries[0]) - 1:02d}XX" if len(centuries) == 1 else None


def french_number(value: object) -> str:
    return f"{float(str(value)):g}".replace(".", ",")


def split_values(field: object) -> list[str]:
    return [value for part in str(field or "").split(";") if (value := normalize_spaces(part))]


# Mérimée


def monument_names(title: str, other_names: object) -> Iterator[Draft]:
    yield Draft(FactKind.NAME, title, narrative=False)
    for name in split_values(other_names):
        yield Draft(FactKind.NAME, f"Autre appellation : {name}", narrative=False)


def construction_campaigns(label: str, centuries: object) -> Iterator[Draft]:
    for century in split_values(centuries):
        yield Draft(
            FactKind.CONSTRUCTION,
            f"{label} : {century}",
            date=century_date(century),
            narrative=False,
        )


def construction_dates(dates: object) -> Iterator[Draft]:
    for date in split_values(dates):
        year = date if re.fullmatch(r"\d{4}", date) else None
        yield Draft(FactKind.CONSTRUCTION, f"Date de construction : {date}", date=year)


def monument_authors(authors: object) -> Iterator[Draft]:
    for author in split_values(authors):
        yield Draft(FactKind.AUTHOR, f"Auteur : {author}")


def protections(statuses: object) -> Iterator[Draft]:
    for match in PROTECTION.finditer(normalize_spaces(statuses)):
        year, *month_and_day = map(int, match["date"].split("/"))
        text = f"{match['status'].capitalize()}{match['part'] or ''} monument historique "
        text += "le " if month_and_day else "en "
        yield Draft(
            FactKind.PROTECTION,
            text + french_date(year, *month_and_day),
            date=match["date"].replace("/", "-"),
            narrative=False,
        )


# Plaques


def honored_categories(*categories: object) -> Iterator[Draft]:
    if values := [normalize_spaces(category) for category in categories if category]:
        text = f"La plaque honore : {' ; '.join(values)}"
        yield Draft(FactKind.OTHER, text, narrative=False)


def periods(*names: object) -> Iterator[Draft]:
    if values := [normalize_spaces(name) for name in names if name]:
        yield Draft(FactKind.EVENT, f"Période : {' ; '.join(values)}", narrative=False)


# Streets


def naming_decree(date: object) -> Iterator[Draft]:
    if match := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(date or "")):
        text = f"Dénomination par arrêté du {french_date(*map(int, match.groups()))}"
        yield Draft(FactKind.EVENT, text, date=match[0], narrative=False)


def street_size(length: object, width: object) -> Iterator[Draft]:
    if length and width:
        text = f"Longueur : {french_number(length)} m ; largeur : {french_number(width)} m"
        yield Draft(FactKind.DESCRIPTION, text, narrative=False)


# Wikidata

VALUE_TEMPLATES = {
    "P84": (FactKind.AUTHOR, "Architecte", True),
    "P149": (FactKind.DESCRIPTION, "Style", False),
    "P1435": (FactKind.PROTECTION, "Protection", False),
    "P138": (FactKind.NAME_ORIGIN, "Nommé d'après", True),
}
DATE_TEMPLATES = {
    "P571": (FactKind.CONSTRUCTION, "Création ou construction"),
    "P576": (FactKind.DEMOLITION, "Disparition ou démolition"),
}


def wikidata_date(statement: Mapping[str, str]) -> tuple[str, str] | None:
    """French text and EDTF date of a Wikidata time, as precise as Wikidata says it is."""
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})T", statement.get("time", ""))
    if not match:
        return None
    year, month, day = map(int, match.groups())
    match int(statement["precision"]):
        case 11:
            return french_date(year, month, day), f"{year:04d}-{month:02d}-{day:02d}"
        case 10:
            return french_date(year, month), f"{year:04d}-{month:02d}"
        case 9:
            return french_date(year), f"{year:04d}"
        case 8:
            return f"années {year // 10 * 10}", f"{year // 10:03d}X"
        case 7:
            century = (year - 1) // 100 + 1
            return french_century(century), f"{century - 1:02d}XX"
    return None


def wikidata_period(statement: Mapping[str, str]) -> str:
    start, end = (
        match[0] if (match := re.match(r"\d{4}(?=-)", statement.get(name, ""))) else None
        for name in ("start", "end")
    )
    if start and end:
        return f" (de {start} à {end})"
    if start:
        return f" (à partir de {start})"
    return f" (jusqu'en {end})" if end else ""


def wikidata_fact(property_id: str, statement: Mapping[str, str]) -> Draft | None:
    if property_id in DATE_TEMPLATES:
        kind, label = DATE_TEMPLATES[property_id]
        date = wikidata_date(statement)
        return Draft(kind, f"{label} : {date[0]}", date=date[1]) if date else None

    value = statement.get("label")
    if value is None:
        return None
    if property_id in VALUE_TEMPLATES:
        kind, label, narrative = VALUE_TEMPLATES[property_id]
        return Draft(kind, f"{label} : {value}", narrative=narrative)
    if property_id == "P793":
        date = wikidata_date(statement)
        text = f"Événement : {value}" + (f" ({date[0]})" if date else "")
        return Draft(FactKind.EVENT, text, date=date[1] if date else None)
    if property_id == "P551":
        return Draft(FactKind.PERSON, f"Y a résidé : {value}{wikidata_period(statement)}")
    if property_id == "P127":
        kind = FactKind.PERSON if statement.get("human") == "true" else FactKind.OTHER
        return Draft(kind, f"Propriétaire : {value}{wikidata_period(statement)}")
    raise ValueError(f"no template for {property_id}")


# Persons a street is named after (ADR-0048). Each fact names its person: a street can honor two.

NAMESAKE_LABELS = {
    "P569": "Naissance de {person}",
    "P570": "Décès de {person}",
    "P106": "Activité de {person}",
    "P101": "Domaine de {person}",
    "P69": "Études de {person}",
    "P108": "Employeur de {person}",
    "P39": "Fonction de {person}",
    "P166": "Distinction de {person}",
    "P463": "Appartenance de {person}",
    "P800": "Œuvre notable de {person}",
    "P26": "Conjoint ou conjointe de {person}",
    "P40": "Enfant de {person}",
    "P22": "Père de {person}",
    "P25": "Mère de {person}",
    "P3373": "Frère ou sœur de {person}",
    "P737": "Influence reçue par {person}",
    "P802": "Élève de {person}",
}
GENDERED_PROPERTIES = frozenset({"P106", "P39"})


def namesake_fact(
    property_id: str, statement: Mapping[str, str], person: str, gender: str | None
) -> Draft | None:
    if property_id not in NAMESAKE_LABELS:
        raise ValueError(f"no template for {property_id}")
    head = NAMESAKE_LABELS[property_id].format(person=person)
    if re.match(r"[AEIOUYÉÈÊÀÂÎÔŒ]", person):
        head = head.replace(f" de {person}", f" d'{person}")
    value = statement.get("label")
    if gender and property_id in GENDERED_PROPERTIES:
        value = statement.get(f"{gender}_label", value)

    if property_id in ("P569", "P570"):
        date = wikidata_date(statement)
        parts = [part for part in (date[0] if date else None, value) if part]
        if not parts:
            return None
        return Draft(
            FactKind.NAMESAKE, f"{head} : {', '.join(parts)}", date=date[1] if date else None
        )
    if value is None:
        return None
    if property_id == "P166":
        date = wikidata_date(statement)
        suffix = f" ({date[0]})" if date else ""
        return Draft(FactKind.NAMESAKE, f"{head} : {value}{suffix}", date=date[1] if date else None)
    if property_id == "P39":
        return Draft(FactKind.NAMESAKE, f"{head} : {value}{wikidata_period(statement)}")
    return Draft(FactKind.NAMESAKE, f"{head} : {value}")
