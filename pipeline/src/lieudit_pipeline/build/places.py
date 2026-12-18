"""The whole build: from the records of every source to the places, their facts and the rest."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from lieudit_pipeline.build.eligibility import has_enough_facts
from lieudit_pipeline.build.memorial import is_memorial
from lieudit_pipeline.build.normalize import (
    Origin,
    PlaceDraft,
    build_monuments,
    build_plaques,
    build_streets,
)
from lieudit_pipeline.build.resolve import attach_former_names, attach_wikidata
from lieudit_pipeline.build.spatial import Spatial
from lieudit_pipeline.models import DroppedRecord, Fact, Place
from lieudit_pipeline.sources.base import SourceRecord

# Longitudes, then latitudes.
PARIS_BOUNDS = ((2.22, 2.47), (48.80, 48.91))


@dataclass(frozen=True)
class SourceData:
    origin: Origin
    records: Sequence[SourceRecord]


@dataclass(frozen=True)
class BuildResult:
    places: list[Place]
    facts: list[Fact]
    dropped: list[DroppedRecord]


def build_places(
    sources: Mapping[str, SourceData],
    excluded: frozenset[str],
    corrections: Mapping[str, str] | None = None,
) -> BuildResult:
    """`corrections`: the names corrected by hand, by place ID (ADR-0061)."""
    spatial = Spatial()
    merimee, plaque_data = sources["merimee"], sources["paris-plaques"]
    street_data, former_data = sources["paris-streets"], sources["paris-streets-former"]
    wikidata, district_data = sources["wikidata"], sources["paris-districts"]

    monuments, dropped_monuments = build_monuments(merimee.records, merimee.origin)
    plaques, dropped_plaques = build_plaques(plaque_data.records, plaque_data.origin)
    footprints: dict[str, object] = {}
    for record in street_data.records:
        footprints.setdefault(record.record_id, record.fields["geometry"])
    streets, dropped_streets = build_streets(
        street_data.records, spatial.points_inside(footprints), street_data.origin
    )

    drafts = [*monuments, *plaques, *streets]
    districts = find_districts(drafts, district_data.records, spatial)
    dropped = [*dropped_monuments, *dropped_plaques, *dropped_streets]
    dropped += [
        DroppedRecord(
            source_id=draft.facts[0].source_id,
            record_id=draft.facts[0].source_record_id,
            reason="outside Paris",
        )
        for draft in drafts
        if draft.id not in districts
    ]
    streets = [street for street in streets if street.id in districts]
    monuments = [monument for monument in monuments if monument.id in districts]

    dropped += attach_former_names(streets, former_data.records, former_data.origin)
    dropped += attach_wikidata(
        monuments,
        streets,
        {f"street-{identifier}": footprint for identifier, footprint in footprints.items()},
        wikidata.records,
        wikidata.origin,
        spatial,
    )

    places, facts = [], []
    for draft in sorted(drafts, key=lambda draft: draft.id):
        if draft.id not in districts:
            continue
        facts += draft.facts
        places.append(
            Place(
                id=draft.id,
                kind=draft.kind,
                name=(corrections or {}).get(draft.id, draft.name),
                lat=round(draft.latitude, 6),
                lon=round(draft.longitude, 6),
                district=districts[draft.id],
                address=draft.address,
                themes=(),
                sources=tuple(sorted({fact.source_id for fact in draft.facts})),
                eligible=draft.id not in excluded and has_enough_facts(draft.facts),
                memorial=draft.filed_as_memorial or is_memorial(draft.facts),
            )
        )
    return BuildResult(places=places, facts=facts, dropped=dropped)


def find_districts(
    drafts: Sequence[PlaceDraft], records: Sequence[SourceRecord], spatial: Spatial
) -> dict[str, str]:
    """The district of each place that is in Paris."""
    (west, east), (south, north) = PARIS_BOUNDS
    areas = {f"paris-{int(record.record_id):02d}": record.fields["geometry"] for record in records}
    points = {
        draft.id: (draft.longitude, draft.latitude)
        for draft in drafts
        if west <= draft.longitude <= east and south <= draft.latitude <= north
    }
    return spatial.containing(areas, points)
