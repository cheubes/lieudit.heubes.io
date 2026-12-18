"""Facts that join a place made from another source."""

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import cast

from lieudit_pipeline import config
from lieudit_pipeline.build.normalize import TECHNICAL_CODE, Origin, PlaceDraft, drop
from lieudit_pipeline.build.spatial import Spatial
from lieudit_pipeline.build.templates import Draft, namesake_fact, wikidata_fact
from lieudit_pipeline.build.text import fold, normalize_spaces
from lieudit_pipeline.models import DroppedRecord, FactKind, PlaceKind
from lieudit_pipeline.sources.base import SourceRecord

ARTICLE = r"(?:la |le |l'|les )?"
PART = r"(?:parties? (?:de la |du |de l'|des |de )?)?"
CURRENT_NAMES = (
    re.compile(rf"(?:Actuellement|Aujourd'hui)\s+{PART}{ARTICLE}([^.;(]+)"),
    re.compile(rf"Dénommée?s?\s+{PART}{ARTICLE}(.+?)\s+par\b"),
)

Statements = Mapping[str, Sequence[Mapping[str, str]]]


def streets_by_name(streets: Iterable[PlaceDraft]) -> dict[str, list[PlaceDraft]]:
    by_name = defaultdict(list)
    for street in streets:
        by_name[fold(street.name)].append(street)
    return dict(by_name)


def find_current_name(note: str) -> str | None:
    """The current name that a note gives to its street.

    Between parentheses, "(Actuellement rue X)" is about another street, named to locate this one.
    """
    statement = re.sub(r"\([^)]*\)", "", note)
    matches = (rule.search(statement) for rule in CURRENT_NAMES)
    return next((match[1] for match in matches if match), None)


def attach_former_names(
    streets: Iterable[PlaceDraft], records: Iterable[SourceRecord], origin: Origin
) -> list[DroppedRecord]:
    by_name = streets_by_name(streets)
    dropped = []
    for record in records:
        name = normalize_spaces(record.fields["typo_min"])
        note = normalize_spaces(record.fields["historique"])
        if TECHNICAL_CODE.search(name):
            dropped.append(drop(record, "technical code, not a name"))
            continue
        current = find_current_name(note)
        candidates = by_name.get(fold(current), []) if current else []
        if len(candidates) != 1:
            reason = "several current streets have this name" if candidates else "no current street"
            dropped.append(drop(record, reason))
            continue
        date = str(record.fields["date_voie_ancienne"] or "") or None
        fact = Draft(
            FactKind.FORMER_NAME,
            f"Ancien nom : {name}. {note}",
            date=date,
            narrative=not TECHNICAL_CODE.search(note),
        )
        candidates[0].add_facts([fact], record.record_id, origin)
    return dropped


def attach_wikidata(
    monuments: Iterable[PlaceDraft],
    streets: Iterable[PlaceDraft],
    footprints: Mapping[str, object],
    records: Iterable[SourceRecord],
    origin: Origin,
    spatial: Spatial,
) -> list[DroppedRecord]:
    by_reference = {monument.id: monument for monument in monuments}
    dropped = []
    street_records = []
    namesakes = {}
    for record in records:
        if record.fields["kind"] == "namesake":
            namesakes[record.record_id] = record
            continue
        references = cast(Sequence[str], record.fields["merimee_references"])
        if not references:
            street_records.append(record)
            continue
        identifiers = sorted(f"mh-{reference.lower()}" for reference in references)
        monument = next((by_reference[i] for i in identifiers if i in by_reference), None)
        if monument is None:
            dropped.append(drop(record, "no monument has its Mérimée reference"))
        else:
            dropped += add_statements(monument, record, origin)

    matches, unmatched = match_streets(streets, footprints, street_records, spatial)
    honored = set()
    for record, street in matches:
        dropped += add_statements(street, record, origin)
        for person in cast(Sequence[str], record.fields["namesakes"]):
            if person in namesakes:
                add_namesake(street, namesakes[person], origin)
                honored.add(person)
    dropped += [
        drop(record, "no street is named after this person")
        for person, record in namesakes.items()
        if person not in honored
    ]
    return dropped + unmatched


def match_streets(
    streets: Iterable[PlaceDraft],
    footprints: Mapping[str, object],
    records: Iterable[SourceRecord],
    spatial: Spatial,
) -> tuple[list[tuple[SourceRecord, PlaceDraft]], list[DroppedRecord]]:
    """Match each record with the nearest street that has its name."""
    by_name = streets_by_name(streets)
    dropped = []
    pairs = []
    for record in records:
        label = re.sub(r"\s*\([^)]*\)$", "", str(record.fields["label"]))
        point = re.fullmatch(r"Point\((\S+) (\S+)\)", str(record.fields["coordinates"]))
        candidates = by_name.get(fold(label), [])
        if not candidates or not point:
            dropped.append(drop(record, "no current street has its name"))
            continue
        location = (float(point[1]), float(point[2]))
        pairs += [(record, street, location) for street in candidates]

    distances = spatial.distances(footprints, [(street.id, point) for _, street, point in pairs])
    nearest: dict[str, tuple[float, SourceRecord, PlaceDraft]] = {}
    for (record, street, _), distance in zip(pairs, distances, strict=True):
        if record.record_id not in nearest or distance < nearest[record.record_id][0]:
            nearest[record.record_id] = (distance, record, street)

    matches = []
    for distance, record, street in nearest.values():
        if distance <= config.MAXIMUM_STREET_DISTANCE_METERS:
            matches.append((record, street))
        else:
            dropped.append(drop(record, "the street with its name is too far"))
    return matches, dropped


def add_namesake(street: PlaceDraft, record: SourceRecord, origin: Origin) -> None:
    person = record.fields["label"]
    if not person:
        return
    gender = cast(str | None, record.fields["gender"])
    drafts = [
        draft
        for property_id, statements in cast(Statements, record.fields["statements"]).items()
        for statement in statements
        if (draft := namesake_fact(property_id, statement, str(person), gender))
    ]
    street.add_facts(drafts, record.record_id, origin)


def add_statements(place: PlaceDraft, record: SourceRecord, origin: Origin) -> list[DroppedRecord]:
    has_origin = any(fact.kind == FactKind.NAME_ORIGIN for fact in place.facts)
    drafts = []
    dropped = []
    for property_id, statements in cast(Statements, record.fields["statements"]).items():
        if property_id == "P576" and place.kind == PlaceKind.MONUMENT:
            continue  # It can be the end of an institution, not of its building (ADR-0028).
        if property_id == "P138" and place.kind == PlaceKind.STREET and has_origin:
            continue  # It repeats the origin given by the city.
        for statement in statements:
            is_person = property_id == "P551" or statement.get("human") == "true"
            if property_id == "P551" and statement.get("human") == "false":
                # An animal of the ménagerie: the rules of persons do not fit it (ADR-0062).
                dropped.append(drop(record, f"not a human: {statement.get('value')}, P551"))
            elif is_person and "death" not in statement:
                reason = f"person without a date of death: {statement.get('value')}, {property_id}"
                dropped.append(drop(record, reason))
            elif draft := wikidata_fact(property_id, statement):
                drafts.append(draft)
    place.add_facts(drafts, record.record_id, origin)
    return dropped
