"""Synthetic records, with the fields of each source, for the cases the extracts do not hold."""

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from lieudit_pipeline.build.normalize import Origin
from lieudit_pipeline.build.places import BuildResult, SourceData, build_places
from lieudit_pipeline.models import Fact, Place
from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.base import SourceRecord
from lieudit_pipeline.sources.merimee import MERIMEE
from lieudit_pipeline.sources.paris_plaques import PLAQUES
from lieudit_pipeline.sources.paris_streets import CURRENT_STREETS, FORMER_STREETS

RETRIEVED_AT = datetime(2030, 1, 2, 3, 4, 5, tzinfo=UTC)

# One invented district: 0.02 degrees wide, around 2.35, 48.85.
WEST, EAST, SOUTH, NORTH = 2.34, 2.36, 48.84, 48.86


def square(west: float, south: float, size: float) -> dict[str, object]:
    east, north = west + size, south + size
    ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    return {"type": "Polygon", "coordinates": [ring]}


def monument(record_id: str = "PA99", **fields: object) -> SourceRecord:
    defaults = {name: "" for name in MERIMEE.fields} | {
        "Titre_editorial_de_la_notice": "Hôtel de la Girafe",
        "coordonnees_au_format_WGS84": "48.85,2.35",
    }
    return SourceRecord("merimee", record_id, {**defaults, **fields})


def plaque(record_id: str = "9001", **fields: object) -> SourceRecord:
    defaults: dict[str, object] = dict.fromkeys(PLAQUES.fields) | {
        "titre": "Zélie Martin",
        "retranscription": "ICI VÉCUT / ZÉLIE MARTIN",
        "geo_point_2d": {"lon": 2.35, "lat": 48.85},
    }
    return SourceRecord("paris-plaques", record_id, {**defaults, **fields})


def street(record_id: str = "9101", **fields: object) -> SourceRecord:
    defaults: dict[str, object] = dict.fromkeys(CURRENT_STREETS.fields) | {
        "typo_min": "rue Imaginaire",
        "geometry": square(2.35, 48.85, 0.001),
    }
    return SourceRecord("paris-streets", record_id, {**defaults, **fields})


def former_street(name: str, note: str, record_id: str = "9201") -> SourceRecord:
    fields = dict.fromkeys(FORMER_STREETS.fields, "") | {"typo_min": name, "historique": note}
    return SourceRecord("paris-streets-former", record_id, fields)


def item(
    record_id: str = "Q99",
    *,
    references: Sequence[str] = (),
    label: str = "rue Imaginaire",
    point: tuple[float, float] = (2.3505, 48.8505),
    statements: Mapping[str, Sequence[Mapping[str, str]]] | None = None,
    namesakes: Sequence[str] = (),
) -> SourceRecord:
    fields = {
        "kind": "item",
        "label": label,
        "coordinates": f"Point({point[0]} {point[1]})",
        "merimee_references": list(references),
        "statements": statements or {},
        "namesakes": list(namesakes),
    }
    return SourceRecord("wikidata", record_id, fields)


def namesake(
    record_id: str = "Q98",
    *,
    label: str | None = "Zélie Martin",
    gender: str | None = "female",
    statements: Mapping[str, Sequence[Mapping[str, str]]] | None = None,
) -> SourceRecord:
    fields = {"kind": "namesake", "label": label, "gender": gender, "statements": statements or {}}
    return SourceRecord("wikidata", record_id, fields)


DISTRICT = SourceRecord(
    "paris-districts", "5", {"l_ar": "5ème Ardt", "geometry": square(WEST, SOUTH, EAST - WEST)}
)


def build(*records: SourceRecord, excluded: frozenset[str] = frozenset()) -> BuildResult:
    sources = {
        source_id: SourceData(
            origin=Origin(adapter.source, RETRIEVED_AT),
            records=[record for record in (*records, DISTRICT) if record.source_id == source_id],
        )
        for source_id, adapter in ADAPTERS.items()
    }
    return build_places(sources, excluded)


def only_place(result: BuildResult) -> Place:
    [place] = result.places
    return place


def texts(facts: Sequence[Fact], kind: str | None = None) -> list[str]:
    return [fact.text for fact in facts if kind is None or fact.kind == kind]


def reasons(result: BuildResult) -> dict[str, str]:
    return {record.record_id: record.reason for record in result.dropped}
