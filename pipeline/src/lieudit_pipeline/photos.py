"""Photos of the published monuments of a district, in data/published/ (ADR-0080)."""

import hashlib
import html
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from io import BytesIO
from pathlib import Path

import httpx2
import yaml
from PIL import Image, ImageOps
from pydantic import TypeAdapter

from lieudit_pipeline import config
from lieudit_pipeline.export import (
    LICENSE_DATA,
    Row,
    describe_attribution,
    dump_row,
    read_lines,
    remove_stale_photos,
    write_contents,
)
from lieudit_pipeline.models import Model, Photo, PlaceKind
from lieudit_pipeline.sources.commons import (
    CommonsFile,
    download_image,
    fetch_files,
    fetch_images,
    normalize_file_name,
)

IMAGE_TYPES = frozenset({"image/jpeg", "image/png"})
NO_CREDIT_LICENSES = frozenset({"CC0", "Public domain"})
CREDIT_LICENSE = re.compile(r"CC BY(-SA)? \d\.\d( [a-z]{2,})?")
LICENSE_URL = re.compile(r"^https?://(?:www\.)?creativecommons\.org/")


class PhotosError(ValueError):
    """The photos of the district cannot be published."""


class PhotoExclusion(Model):
    file: str
    reason: str
    date: date


PHOTO_EXCLUSIONS = TypeAdapter(list[PhotoExclusion])


@dataclass(frozen=True)
class PhotosResult:
    photos: int
    # Each monument without a photo, and why.
    left_out: Sequence[tuple[str, str]]
    sheet: Path


def publish_photos(client: httpx2.Client, district: str) -> PhotosResult:
    directory = config.PUBLISHED_DIRECTORY
    places = {str(row["id"]): row for row in read_lines(directory / "places.jsonl")}
    monuments = {
        place_id: row
        for place_id, row in places.items()
        if row["district"] == district and row["kind"] == PlaceKind.MONUMENT
    }
    if not monuments:
        raise PhotosError(f"no published monument in {district}")

    excluded = read_excluded_photos(config.PHOTO_EXCLUSIONS_PATH)
    previous = {
        photo.place_id: photo
        for photo in (Photo.model_validate(row) for row in read_lines(directory / "photos.jsonl"))
    }
    chosen, left_out = choose_files(monuments, fetch_images(client), excluded)
    files = fetch_files(client, chosen.values())

    photos: dict[str, Photo] = {}
    copies: dict[str, bytes] = {}
    for place_id, name in chosen.items():
        file = files.get(name)
        reason = "no longer on Commons" if file is None else find_defect(file)
        if file is None or reason is not None:
            left_out[place_id] = f"{name}: {reason}"
            continue
        old = previous.get(place_id)
        if old and old.source_sha1 == file.sha1 and copy_path(place_id).exists():
            photos[place_id] = describe_photo(place_id, file, old)
            continue
        copy, (width, height) = reduce_image(file, download_image(client, file))
        copies[place_id] = copy
        photos[place_id] = describe_photo(place_id, file, None, copy, width, height)

    # Nothing is written before every photo is ready.
    others = {
        place_id: photo
        for place_id, photo in previous.items()
        if place_id in places and place_id not in monuments and photo.file not in excluded
    }
    write_photos(others | photos, copies)
    return PhotosResult(
        photos=len(photos),
        left_out=[(str(monuments[place_id]["name"]), why) for place_id, why in left_out.items()],
        sheet=write_sheet(district, monuments, photos, left_out),
    )


def read_excluded_photos(path: Path) -> frozenset[str]:
    if not path.exists():
        return frozenset()
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return frozenset(
        normalize_file_name(exclusion.file)
        for exclusion in PHOTO_EXCLUSIONS.validate_python(entries)
    )


def choose_files(
    monuments: Mapping[str, Row], images: Mapping[str, Sequence[str]], excluded: frozenset[str]
) -> tuple[dict[str, str], dict[str, str]]:
    """The file of each monument, and why the others have none."""
    by_place = {f"mh-{reference.lower()}": names for reference, names in images.items()}
    chosen, left_out = {}, {}
    for place_id in monuments:
        names = by_place.get(place_id, ())
        accepted = [name for name in names if name not in excluded]
        if accepted:
            chosen[place_id] = accepted[0]
        else:
            left_out[place_id] = "excluded" if names else "no image on Wikidata"
    return chosen, left_out


def find_defect(file: CommonsFile) -> str | None:
    """Why a file cannot be published, or nothing when it can."""
    if file.mime not in IMAGE_TYPES:
        return f"not a photo ({file.mime})"
    if max(file.width, file.height) < config.MINIMUM_PHOTO_PIXELS:
        return f"too small ({file.width} x {file.height})"
    if file.license not in NO_CREDIT_LICENSES:
        if not CREDIT_LICENSE.fullmatch(file.license):
            return f"license not accepted ({file.license or 'none'})"
        if file.author is None:
            return "no author to credit"
    if file.license != "Public domain" and not LICENSE_URL.match(file.license_url or ""):
        return "no address for its license"
    return None


def describe_photo(
    place_id: str,
    file: CommonsFile,
    old: Photo | None,
    copy: bytes = b"",
    width: int = 0,
    height: int = 0,
) -> Photo:
    public_domain = file.license == "Public domain"
    return Photo(
        place_id=place_id,
        file=file.name,
        page_url=file.page_url,
        author=file.author,
        license=file.license,
        license_url=None
        if public_domain
        else LICENSE_URL.sub("https://creativecommons.org/", file.license_url or ""),
        width=old.width if old else width,
        height=old.height if old else height,
        source_sha1=file.sha1,
        copy_sha256=old.copy_sha256 if old else hashlib.sha256(copy).hexdigest(),
        retrieved_at=old.retrieved_at if old else datetime.now(UTC).replace(microsecond=0),
    )


def reduce_image(file: CommonsFile, content: bytes) -> tuple[bytes, tuple[int, int]]:
    try:
        with Image.open(BytesIO(content)) as original:
            image = ImageOps.exif_transpose(original).convert("RGBA")
    except OSError as error:
        raise PhotosError(f"{file.name}: unreadable image") from error
    opaque = Image.new("RGB", image.size, "white")
    opaque.paste(image, mask=image.getchannel("A"))
    opaque.thumbnail((config.PHOTO_PIXELS, config.PHOTO_PIXELS), Image.Resampling.LANCZOS)
    copy = BytesIO()
    opaque.save(copy, "WEBP", quality=config.PHOTO_QUALITY, method=6)
    return copy.getvalue(), opaque.size


# Files


def copy_path(place_id: str) -> Path:
    return config.PUBLISHED_DIRECTORY / "photos" / f"{place_id}.webp"


def write_photos(photos: Mapping[str, Photo], copies: Mapping[str, bytes]) -> None:
    rows = [photos[place_id].model_dump(mode="json") for place_id in sorted(photos)]
    facts = read_lines(config.PUBLISHED_DIRECTORY / "facts.jsonl")
    contents: dict[str, str | bytes] = {
        **{f"photos/{place_id}.webp": copy for place_id, copy in copies.items()},
        "photos.jsonl": "".join(map(dump_row, rows)),
        "LICENSE-DATA.md": LICENSE_DATA,
        "ATTRIBUTION.md": describe_attribution(facts, rows),
    }
    if not config.PHOTO_EXCLUSIONS_PATH.exists():
        contents[config.PHOTO_EXCLUSIONS_PATH.name] = "[]\n"
    (config.PUBLISHED_DIRECTORY / "photos").mkdir(exist_ok=True)
    write_contents(contents)
    remove_stale_photos(rows)


def write_sheet(
    district: str,
    monuments: Mapping[str, Row],
    photos: Mapping[str, Photo],
    left_out: Mapping[str, str],
) -> Path:
    """The page on which the maintainer looks at the photos before publishing them."""

    def describe_place(place_id: str) -> str:
        place = monuments[place_id]
        return html.escape(
            ", ".join(str(part) for part in (place["name"], place["address"]) if part)
        )

    figures = "\n".join(
        f'<figure><img src="{html.escape(copy_path(place_id).as_uri())}" alt="">'
        f"<figcaption><b>{describe_place(place_id)}</b><br>"
        f"{html.escape(f'{photo.author or "-"}, {photo.license}')}<br>"
        f'<a href="{html.escape(photo.page_url)}">{html.escape(photo.file)}</a>'
        f"</figcaption></figure>"
        for place_id, photo in photos.items()
    )
    missing = "\n".join(
        f"<li>{describe_place(place_id)}: {html.escape(reason)}</li>"
        for place_id, reason in left_out.items()
    )
    path = config.PHOTO_SHEETS_DIRECTORY / f"{district}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""<!doctype html>
<meta charset="utf-8">
<title>Photos of {district}</title>
<style>
  body {{ font-family: sans-serif; }}
  main {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 24px; }}
  figure {{ margin: 0; overflow-wrap: anywhere; }}
  img {{ max-width: 100%; max-height: 420px; }}
</style>
<h1>{district}: {len(photos)} photos</h1>
<main>
{figures}
</main>
<h2>Without a photo</h2>
<ul>
{missing}
</ul>
""",
        encoding="utf-8",
    )
    return path
