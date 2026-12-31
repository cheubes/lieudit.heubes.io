"""Publication of a district in data/published/, the only input of the site."""

import json
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from statistics import median
from typing import cast

import duckdb

from lieudit_pipeline import config
from lieudit_pipeline.build.spatial import Spatial
from lieudit_pipeline.build.text import fold
from lieudit_pipeline.db import read_facts
from lieudit_pipeline.exclusions import read_excluded_places
from lieudit_pipeline.llm.run import current_stories
from lieudit_pipeline.models import Fact, Language, Place, PlaceKind, Story, StoryStatus, Theme
from lieudit_pipeline.review import Reviewed, read_reviewed
from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.commons import SOURCE as COMMONS

MAXIMUM_SLUG_CHARACTERS = 60

Row = dict[str, object]

LICENSE_DATA = """\
# Licenses of the published data

| Files | License |
|---|---|
| `places.jsonl`, `facts.jsonl`, `districts.json` | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| `stories.jsonl`, `slugs.json`, `meta.json`, `exclusions.yml`, `corrections.yml`, `photos.jsonl`, `photo-exclusions.yml`, `reviews/` | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `photos/` | The license of each photo, with its author, in `photos.jsonl` |

The places, the facts and the districts derive from datasets of the Ville de Paris published under
the ODbL, so they are under the same license. Their sources, with their own licenses, are listed in
`ATTRIBUTION.md`.

The photos come from Wikimedia Commons. They are reduced copies, under the license of the original.
"""  # noqa: E501


class ExportError(ValueError):
    """The district cannot be published yet."""


@dataclass(frozen=True)
class ExportResult:
    published: int
    # Places of the district left out, by reason.
    left_out: Mapping[str, int]


def export_district(connection: duckdb.DuckDBPyConnection, district: str) -> ExportResult:
    reviewed = read_reviewed(connection, district)
    if not reviewed.stories:
        raise ExportError("no verified story")

    excluded = read_excluded_places(config.EXCLUSIONS_PATH)
    doubted = {
        story.key for story in current_stories(connection, district, [StoryStatus.NEEDS_REVIEW])
    }
    reasons = {
        place_id: find_reason(reviewed, place_id, place_id in excluded, doubted)
        for place_id in reviewed.places
    }
    published = [place_id for place_id, reason in reasons.items() if reason is None]
    write_files(connection, district, reviewed, published, excluded)
    return ExportResult(
        published=len(published),
        left_out=Counter(reason for reason in reasons.values() if reason is not None),
    )


def find_reason(reviewed: Reviewed, place_id: str, excluded: bool, doubted: set[str]) -> str | None:
    """Why a place cannot be published, or nothing when it can."""
    if excluded:
        return "excluded"
    keys = [f"{place_id}--{language}" for language in Language]
    if not {story.key for story in reviewed.stories}.issuperset(keys):
        if doubted.intersection(keys):
            return "a story waits for the verdict of the maintainer"
        return "no verified story in both languages"
    return None


# Files


def write_files(
    connection: duckdb.DuckDBPyConnection,
    district: str,
    reviewed: Reviewed,
    published: Sequence[str],
    excluded: frozenset[str],
) -> None:
    directory = config.PUBLISHED_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)

    old_places = {str(row["id"]): row for row in read_lines(directory / "places.jsonl")}
    # An excluded place leaves at the next export, whatever its district.
    kept = {
        place_id
        for place_id, row in old_places.items()
        if row["district"] != district and place_id not in excluded
    }
    stories = {story.key: story for story in reviewed.stories}
    new_facts = read_facts(connection, published)

    places = [old_places[place_id] for place_id in kept] + [
        publish_place(
            reviewed.places[place_id],
            stories[f"{place_id}--{Language.FRENCH}"],
            stories[f"{place_id}--{Language.ENGLISH}"],
            reviewed.memorial(place_id),
        )
        for place_id in published
    ]
    facts = [row for row in read_lines(directory / "facts.jsonl") if row["place_id"] in kept] + [
        publish_fact(fact) for place_id in published for fact in new_facts[place_id]
    ]
    story_rows = [
        row for row in read_lines(directory / "stories.jsonl") if row["place_id"] in kept
    ] + [
        publish_story(stories[f"{place_id}--{lang}"]) for place_id in published for lang in Language
    ]

    places.sort(key=lambda row: str(row["id"]))
    facts.sort(key=lambda row: fact_order(str(row["id"])))
    story_rows.sort(key=lambda row: (str(row["place_id"]), str(row["lang"])))

    published_ids = {row["id"] for row in places}
    slugs = read_json(directory / "slugs.json")
    for place in places:
        slugs.setdefault(str(place["id"]), make_slug(str(place["name"]), str(place["id"])))

    photos = [
        row for row in read_lines(directory / "photos.jsonl") if row["place_id"] in published_ids
    ]

    contents: dict[str, str | bytes] = {
        "places.jsonl": "".join(map(dump_row, places)),
        "facts.jsonl": "".join(map(dump_row, facts)),
        "stories.jsonl": "".join(map(dump_row, story_rows)),
        "slugs.json": dump_document(slugs),
        "districts.json": dump_document(describe_districts(connection, places)),
        "meta.json": dump_document(describe_publication(places, facts, story_rows)),
        "LICENSE-DATA.md": LICENSE_DATA,
        "ATTRIBUTION.md": describe_attribution(facts, photos),
    }
    if (directory / "photos.jsonl").exists():
        contents["photos.jsonl"] = "".join(map(dump_row, photos))
    if not config.EXCLUSIONS_PATH.exists():
        contents[config.EXCLUSIONS_PATH.name] = "[]\n"
    # Everything is computed before the first file changes.
    write_contents(contents)
    remove_stale_photos(photos)


def write_contents(contents: Mapping[str, str | bytes]) -> None:
    for name, content in contents.items():
        partial = config.PUBLISHED_DIRECTORY / f"{name}.partial"
        partial.write_bytes(content.encode() if isinstance(content, str) else content)
        partial.replace(config.PUBLISHED_DIRECTORY / name)


def remove_stale_photos(photos: Iterable[Row]) -> None:
    kept = {f"{photo['place_id']}.webp" for photo in photos}
    for path in (config.PUBLISHED_DIRECTORY / "photos").glob("*.webp"):
        if path.name not in kept:
            path.unlink()


def read_lines(path: Path) -> list[Row]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def read_json(path: Path) -> dict[str, object]:
    content = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return cast(dict[str, object], content)


def dump_row(row: Mapping[str, object]) -> str:
    return json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"


def dump_document(document: object) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def fact_order(identifier: str) -> tuple[str, str, int]:
    place_id, source_id, number = identifier.split("/")
    return place_id, source_id, int(number)


def publish_place(place: Place, french_story: Story, english_story: Story, memorial: bool) -> Row:
    """The themes are those of the French story, and war and resistance from either story, as
    for a memorial place (ADR-0063)."""
    themes = list(french_story.themes)
    if Theme.WAR_AND_RESISTANCE in english_story.themes and Theme.WAR_AND_RESISTANCE not in themes:
        themes.append(Theme.WAR_AND_RESISTANCE)
    row = place.model_dump(mode="json", exclude={"eligible"})
    return row | {"memorial": memorial, "themes": [theme.value for theme in themes]}


def publish_fact(fact: Fact) -> Row:
    return fact.model_dump(mode="json", exclude={"narrative"})


def publish_story(story: Story) -> Row:
    row = story.model_dump(mode="json", exclude={"paragraph_breaks", "run_id"})
    return row | {"body": story.body}


def make_slug(name: str, place_id: str) -> str:
    """The name in kebab-case, cut at a word, then the identifier without its prefix."""
    words = fold(name).split()
    slug = ""
    for word in words:
        longer = f"{slug}-{word}" if slug else word
        if len(longer) > MAXIMUM_SLUG_CHARACTERS:
            break
        slug = longer
    identifier = re.sub(r"^(mh|plaque|street)-", "", place_id)
    return f"{slug}-{identifier}" if slug else identifier


# Documents


def describe_districts(connection: duckdb.DuckDBPyConnection, places: Sequence[Row]) -> list[Row]:
    """The center of a district is the median position of its published places: the woods of
    Boulogne and Vincennes pull the centroid of the polygon away from them (ADR-0074)."""
    rows = connection.execute(
        "SELECT record_id, fields->'geometry' FROM records WHERE source_id = 'paris-districts'"
    ).fetchall()
    centroids = Spatial().centroids({number: json.loads(geometry) for number, geometry in rows})
    positions: dict[str, list[tuple[float, float]]] = {}
    for place in places:
        position = cast(float, place["lon"]), cast(float, place["lat"])
        positions.setdefault(str(place["district"]), []).append(position)
    for district, points in positions.items():
        longitudes, latitudes = zip(*points, strict=True)
        centroids[str(int(district.removeprefix("paris-")))] = median(longitudes), median(latitudes)
    return [
        {
            "id": f"paris-{number:02d}",
            "number": number,
            "name_fr": f"{number}{'er' if number == 1 else 'e'} arrondissement",
            "name_en": f"{number}{english_suffix(number)} arrondissement",
            "centroid": [round(value, 6) for value in centroids[str(number)]],
        }
        for number in sorted(int(number) for number, _ in rows)
    ]


def english_suffix(number: int) -> str:
    if number in (11, 12, 13):
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")


def describe_publication(
    places: Sequence[Row], facts: Sequence[Row], stories: Sequence[Row]
) -> Row:
    kinds = Counter(str(place["kind"]) for place in places)
    return {
        "updated_at": max((str(fact["retrieved_at"])[:10] for fact in facts), default=None),
        "pipeline_version": version("lieudit-pipeline"),
        "places": len(places),
        "places_by_kind": {kind.value: kinds[kind] for kind in PlaceKind},
        "places_by_district": dict(Counter(str(place["district"]) for place in places)),
        "models": distinct(stories, "model", "verifier_model"),
        "prompt_versions": distinct(
            stories, "prompt_version", "verifier_prompt_version", "memorial_verifier_prompt_version"
        ),
    }


def distinct(rows: Iterable[Row], *names: str) -> list[str]:
    return sorted({str(row[name]) for row in rows for name in names if row.get(name) is not None})


def describe_attribution(facts: Sequence[Row], photos: Sequence[Row]) -> str:
    """Every source of a published fact, of the photos, and of the districts, with its last
    download."""
    dates: dict[str, str] = {}
    for fact in facts:
        source_id, date = str(fact["source_id"]), str(fact["retrieved_at"])[:10]
        dates[source_id] = max(dates.get(source_id, ""), date)
    lines = [
        "# Sources of the published data",
        "",
        "| Source | Publisher | License | Retrieved on |",
        "|---|---|---|---|",
    ]
    if photos:
        dates[COMMONS.id] = max(str(photo["retrieved_at"])[:10] for photo in photos)
    for source in (*(adapter.source for adapter in ADAPTERS.values()), COMMONS):
        if source.id in dates:
            lines.append(
                f"| [{source.name_fr}]({source.dataset_url}) | {source.publisher} "
                f"| {source.license} | {dates[source.id]} |"
            )
    districts = ADAPTERS["paris-districts"].source
    lines += [
        "",
        f"The names of the districts, and the centers of those without a published place, come "
        f"from [{districts.name_fr}]({districts.dataset_url}), {districts.publisher}, "
        f"{districts.license}.",
    ]
    return "\n".join(lines) + "\n"
