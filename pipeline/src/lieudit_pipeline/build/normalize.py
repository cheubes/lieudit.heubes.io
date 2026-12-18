"""From the records of the three main sources to places with their facts."""

import hashlib
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from importlib.resources import files

from lieudit_pipeline.build import templates
from lieudit_pipeline.build.memorial import is_memorial_plaque
from lieudit_pipeline.build.sentences import split_sentences
from lieudit_pipeline.build.templates import Draft
from lieudit_pipeline.build.text import normalize_spaces
from lieudit_pipeline.models import DroppedRecord, Fact, FactKind, PlaceKind, Source
from lieudit_pipeline.sources.base import SourceRecord

# Titles that name a type of building, not this one.
GENERIC_TITLE = re.compile(
    r"(?:immeuble|maison|h[oô]tel|boutique|boulangerie|boulangerie-pâtisserie|cr[eè]merie"
    r"|charcuterie|caf[eé]-bar|pharmacie|boucherie|fontaine|synagogue)s?"
    r"|ancien(?:ne)?s? [\w-]+|(?:ancien )?h[oô]tel particulier|h[oô]tel \(ancien\)"
    r"|immeuble,? en bordure du palais-royal",
    re.IGNORECASE,
)
# Codes of streets that had no name yet: "voie AM/19", "dénommée C/5".
TECHNICAL_CODE = re.compile(r"\b[A-Z]{1,2}/\d{1,2}\b")
# Words that the sources write with an unaccented capital, French typography accents (ADR-0061).
ACCENTED_CAPITALS = {
    word: "É" + word[1:]
    for word in (
        "Ecole",
        "Ecoles",
        "Eglise",
        "Eglises",
        "Edouard",
        "Elysée",
        "Elysées",
        "Emile",
        "Epargne",
        "Epée",
        "Etat",
        "Etats",
        "Etienne",
        "Etoile",
        "Evêque",
    )
}
# Mérimée puts the article of a name after it: "Sorbonne (La)".
TRAILING_ARTICLE = re.compile(r"^(?P<name>.+?) \((?P<article>La|Le|Les|L')\)$")
# A line break of the plaques source, inside a name: "Institut National / des Jeunes Sourds".
LINE_BREAK = re.compile(r" / (?=[a-zà-ÿ])")


def place_name(name: str) -> str:
    """The name of a monument or a plaque, as French typography writes it (ADR-0061)."""
    name = LINE_BREAK.sub(" ", name)
    if article := TRAILING_ARTICLE.fullmatch(name):
        separator = "" if article["article"] == "L'" else " "
        name = f"{article['article']}{separator}{article['name']}"
    return re.sub(r"\b\w+\b", lambda word: ACCENTED_CAPITALS.get(word[0], word[0]), name)


def read_validated_persons() -> frozenset[tuple[str, str]]:
    """The persons of Mérimée, by record, that the maintainer accepted as dead (ADR-0035)."""
    path = files("lieudit_pipeline.build").joinpath("validated_persons.tsv")
    lines = path.read_text("utf-8").splitlines()
    return frozenset((record_id, person) for record_id, person in (x.split("\t") for x in lines))


VALIDATED = read_validated_persons()


@dataclass(frozen=True)
class Origin:
    """Where and when a set of records was downloaded."""

    source: Source
    retrieved_at: datetime


@dataclass
class PlaceDraft:
    id: str
    kind: PlaceKind
    name: str
    address: str | None
    longitude: float
    latitude: float
    filed_as_memorial: bool = False
    facts: list[Fact] = field(default_factory=list)

    def add_facts(self, drafts: Iterable[Draft], record_id: str, origin: Origin) -> None:
        source = origin.source
        known = {fact.text for fact in self.facts if fact.source_id == source.id}
        number = sum(fact.source_id == source.id for fact in self.facts)
        template = source.record_url_template
        for draft in drafts:
            if draft.text in known:
                continue
            known.add(draft.text)
            number += 1
            self.facts.append(
                Fact(
                    id=f"{self.id}/{source.id}/{number}",
                    place_id=self.id,
                    kind=draft.kind,
                    text=draft.text,
                    date=draft.date,
                    narrative=draft.narrative,
                    source_id=source.id,
                    source_record_id=record_id,
                    source_url=template.format(id=record_id) if template else source.dataset_url,
                    retrieved_at=origin.retrieved_at,
                )
            )


def merimee_note(text: object) -> object:
    """A note of Mérimée, where `£` separates the paragraphs."""
    return text.replace("£", " ") if isinstance(text, str) else text


def sentence_facts(kind: FactKind, text: object) -> list[Draft]:
    return [Draft(kind, sentence) for sentence in split_sentences(text)]


def street_sentence_facts(kind: FactKind, text: object) -> list[Draft]:
    return [
        Draft(kind, sentence, narrative=not TECHNICAL_CODE.search(sentence))
        for sentence in split_sentences(text)
    ]


def build_monuments(
    records: Iterable[SourceRecord], origin: Origin
) -> tuple[list[PlaceDraft], list[DroppedRecord]]:
    places, dropped = [], []
    for record in records:
        fields = record.fields
        persons = split_persons(fields["Personnes_liees_a_l_edifice"])
        validated = [person for person in persons if (record.record_id, person) in VALIDATED]
        dropped += [
            drop(record, f"person not validated: {person}")
            for person in persons
            if person not in validated
        ]
        coordinates = re.fullmatch(
            r"\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*", str(fields["coordonnees_au_format_WGS84"] or "")
        )
        if not coordinates:
            dropped.append(drop(record, "no coordinates"))
            continue

        title = normalize_spaces(fields["Titre_editorial_de_la_notice"])
        address = normalize_spaces(fields["Adresse_forme_editoriale"]) or None
        name = title
        if address and GENERIC_TITLE.fullmatch(title):
            name = f"{title}, {address.split(' ; ')[0]}"
        place = PlaceDraft(
            id=f"mh-{record.record_id.lower()}",
            kind=PlaceKind.MONUMENT,
            name=place_name(name),
            address=address,
            longitude=float(coordinates[2]),
            latitude=float(coordinates[1]),
        )
        main_campaigns = fields["Siecle_de_la_campagne_principale_de_construction"]
        other_campaigns = fields["Siecle_de_campagne_secondaire_de_construction"]
        precision = normalize_spaces(fields["Precision_de_la_protection"])
        place.add_facts(
            [
                *templates.monument_names(title, fields["Autre_appellation_de_l_edifice"]),
                *templates.construction_campaigns(
                    "Campagne principale de construction", main_campaigns
                ),
                *templates.construction_campaigns(
                    "Campagne secondaire de construction", other_campaigns
                ),
                *templates.construction_dates(fields["Datation_de_l_edifice"]),
                *templates.monument_authors(fields["Auteur_de_l_edifice"]),
                *(
                    Draft(FactKind.PERSON, f"Personne liée à l'édifice : {person}")
                    for person in validated
                ),
                *sentence_facts(FactKind.HISTORY, merimee_note(fields["Historique"])),
                *sentence_facts(
                    FactKind.DESCRIPTION, merimee_note(fields["Description_de_l_edifice"])
                ),
                *templates.protections(fields["Date_et_typologie_de_la_protection"]),
                *([Draft(FactKind.PROTECTION, precision, narrative=False)] if precision else []),
            ],
            record.record_id,
            origin,
        )
        places.append(place)
    return places, dropped


def build_plaques(
    records: Sequence[SourceRecord], origin: Origin
) -> tuple[list[PlaceDraft], list[DroppedRecord]]:
    places, dropped = [], []
    uses = Counter(record.record_id for record in records)
    for record in records:
        fields = record.fields
        person = normalize_spaces(fields["personnalite"])
        name = normalize_spaces(fields["titre"]) or person
        point = fields["geo_point_2d"]
        if not name:
            dropped.append(drop(record, "no title and no person"))
            continue
        if not isinstance(point, Mapping):
            dropped.append(drop(record, "no coordinates"))
            continue

        raw_inscription = str(fields["retranscription"] or "")
        raw_address = str(fields["adresse"] or "")
        identifier = record.record_id
        if uses[identifier] > 1:
            digest = hashlib.sha256(f"{raw_inscription}\n{raw_address}".encode()).hexdigest()
            identifier = f"{identifier}-{digest[:8]}"
        place = PlaceDraft(
            id=f"plaque-{identifier}",
            kind=PlaceKind.PLAQUE,
            name=place_name(name),
            address=normalize_spaces(raw_address) or None,
            longitude=float(point["lon"]),
            latitude=float(point["lat"]),
            filed_as_memorial=is_memorial_plaque(record),
        )
        inscription = clean_inscription(raw_inscription)
        honored = [Draft(FactKind.PERSON, f"Personne honorée : {person}")] if person else []
        place.add_facts(
            [
                Draft(FactKind.NAME, name, narrative=False),
                *([Draft(FactKind.INSCRIPTION, inscription)] if inscription else []),
                *(honored if person != name else []),
                *templates.honored_categories(fields["objet_1"], fields["objet_2"]),
                *templates.periods(fields["periode_1"], fields["periode_2"]),
            ],
            record.record_id,
            origin,
        )
        places.append(place)
    return places, dropped


def build_streets(
    records: Iterable[SourceRecord],
    points: Mapping[str, tuple[float, float]],
    origin: Origin,
) -> tuple[list[PlaceDraft], list[DroppedRecord]]:
    places: dict[str, PlaceDraft] = {}
    dropped = []
    for record in records:
        fields = record.fields
        if record.record_id in places:
            dropped.append(drop(record, "identifier already used"))
            continue
        name = normalize_spaces(fields["typo_min"])
        longitude, latitude = points[record.record_id]
        place = PlaceDraft(
            id=f"street-{record.record_id}",
            kind=PlaceKind.STREET,
            name=name[:1].upper() + name[1:],
            address=name,
            longitude=longitude,
            latitude=latitude,
        )
        place.add_facts(
            [
                Draft(FactKind.NAME, name, narrative=False),
                *street_sentence_facts(FactKind.NAME_ORIGIN, fields["orig"]),
                *street_sentence_facts(FactKind.HISTORY, fields["historique"]),
                *street_sentence_facts(FactKind.HISTORY, fields["ouverture"]),
                *street_sentence_facts(FactKind.OTHER, fields["observation"]),
                *templates.naming_decree(fields["date_arret"]),
                *templates.street_size(fields["longueur"], fields["largeur"]),
            ],
            record.record_id,
            origin,
        )
        places[record.record_id] = place
    return list(places.values()), dropped


def split_persons(field: object) -> list[str]:
    """The persons of a Mérimée field, separated by ";", by "£" or by several spaces."""
    parts = re.split(r";|£|\s{2,}", str(field or ""))
    return list(dict.fromkeys(person for part in parts if (person := normalize_spaces(part))))


def clean_inscription(text: str) -> str:
    """The inscription with its line breaks all written " / ", without its doubled quotes."""
    with_breaks = re.sub(r"\s*[|│]\s*|\s*(?<!\d)/\s*|\s*/(?!\d)\s*", " / ", text)
    return normalize_spaces(re.sub(r'"{2,}', '"', with_breaks))


def drop(record: SourceRecord, reason: str) -> DroppedRecord:
    return DroppedRecord(source_id=record.source_id, record_id=record.record_id, reason=reason)
