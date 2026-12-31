import json
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, unquote

import httpx2
import pytest
from PIL import Image

from lieudit_pipeline import cli, config
from lieudit_pipeline.sources.commons import API, plain_text
from lieudit_pipeline.sources.wikidata import ENDPOINT

GIRAFFE = "mh-pa99000001"
HERON = "mh-pa99000002"
OTHER_DISTRICT = "mh-pa99000003"
BY_SA = "https://creativecommons.org/licenses/by-sa/4.0"


def image(width: int, height: int, kind: str = "JPEG", orientation: int | None = None) -> bytes:
    picture = Image.new("RGB", (width, height), "teal")
    exif = Image.Exif()
    if orientation:
        exif[0x0112] = orientation
    content = BytesIO()
    picture.save(content, kind, exif=exif)
    return content.getvalue()


class FakeCommons:
    """Wikidata and Wikimedia Commons, with invented files."""

    def __init__(self) -> None:
        self.images = [("Q1", "PA99000001", "Girafe.jpg"), ("Q2", "PA99000002", "Heron.jpg")]
        self.files: dict[str, dict[str, object]] = {}
        self.contents: dict[str, bytes] = {}
        self.redirects: dict[str, str] = {}
        self.failures: dict[str, list[httpx2.Response]] = {}
        self.downloads: list[str] = []
        for name in ("Girafe.jpg", "Heron.jpg"):
            self.add(name)

    def add(self, name: str, content: bytes | None = None, **info: object) -> None:
        metadata = {
            "Artist": '<a href="//commons.wikimedia.org/wiki/User:Ada">Ada Exemple</a>',
            "LicenseShortName": "CC BY-SA 4.0",
            "LicenseUrl": BY_SA,
        } | info.pop("metadata", {})  # type: ignore[operator]
        self.contents[name] = content or image(1280, 960)
        self.files[name] = {
            "descriptionurl": f"https://commons.wikimedia.org/wiki/File:{name}",
            "thumburl": f"https://upload.wikimedia.org/{quote(name)}",
            "mime": "image/jpeg",
            "width": 4000,
            "height": 3000,
            "sha1": f"sha1 of {name}",
            "extmetadata": {key: {"value": value} for key, value in metadata.items() if value},
        } | info

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        url = str(request.url)
        if self.failures.get(url):
            return self.failures[url].pop(0)
        if url == ENDPOINT:
            return httpx2.Response(200, json={"results": {"bindings": self.rows()}})
        if url == API:
            return httpx2.Response(200, json={"query": self.query(request)})
        name = unquote(url.removeprefix("https://upload.wikimedia.org/"))
        self.downloads.append(name)
        return httpx2.Response(200, content=self.contents[name])

    def rows(self) -> list[dict[str, dict[str, str]]]:
        return [
            {
                "item": {"value": f"http://www.wikidata.org/entity/{item}"},
                "reference": {"value": reference},
                "image": {"value": f"http://commons.wikimedia.org/wiki/Special:FilePath/{name}"},
            }
            for item, reference, name in self.images
        ]

    def query(self, request: httpx2.Request) -> dict[str, object]:
        titles = parse_qs(request.content.decode())["titles"][0].split("|")
        pages = []
        for title in titles:
            name = title.removeprefix("File:")
            name = self.redirects.get(name, name)
            found = {"imageinfo": [self.files[name]]} if name in self.files else {"missing": True}
            pages.append({"title": f"File:{name}", **found})
        redirects = [
            {"from": f"File:{old}", "to": f"File:{new}"} for old, new in self.redirects.items()
        ]
        return {"pages": pages, "redirects": redirects}


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> FakeCommons:
    fake = FakeCommons()
    monkeypatch.setattr(
        cli, "create_client", lambda: httpx2.Client(transport=httpx2.MockTransport(fake.handle))
    )
    monkeypatch.setattr("time.sleep", lambda _: None)
    publish_places()
    return fake


def publish_places() -> None:
    config.PUBLISHED_DIRECTORY.mkdir(parents=True)
    places = [
        {"id": GIRAFFE, "kind": "monument", "district": "paris-05"},
        {"id": HERON, "kind": "monument", "district": "paris-05"},
        {"id": OTHER_DISTRICT, "kind": "monument", "district": "paris-06"},
        {"id": "plaque-9001", "kind": "plaque", "district": "paris-05"},
    ]
    rows = [place | {"name": f"Nom <{place['id']}>", "address": ""} for place in places]
    write("places.jsonl", "".join(json.dumps(row) + "\n" for row in rows))
    fact = {"source_id": "merimee", "retrieved_at": "2030-01-02T00:00:00Z"}
    write("facts.jsonl", json.dumps(fact) + "\n")
    write("stories.jsonl", "")


def write(name: str, content: str) -> None:
    (config.PUBLISHED_DIRECTORY / name).write_text(content, encoding="utf-8")


def photos(district: str = "paris-05") -> int:
    return cli.main(["photos", "--district", district])


def records() -> dict[str, dict[str, object]]:
    text = (config.PUBLISHED_DIRECTORY / "photos.jsonl").read_text(encoding="utf-8")
    return {row["place_id"]: row for row in map(json.loads, text.splitlines())}


def copies() -> set[str]:
    return {path.stem for path in (config.PUBLISHED_DIRECTORY / "photos").iterdir()}


def contents() -> dict[Path, bytes]:
    return {
        path: path.read_bytes() for path in config.PUBLISHED_DIRECTORY.rglob("*") if path.is_file()
    }


def exclude(name: str) -> None:
    write("photo-exclusions.yml", f"- file: {name}\n  reason: outdated\n  date: 2030-01-02\n")


def test_a_monument_gets_a_reduced_copy_and_its_credit(web: FakeCommons) -> None:
    """AC-PIPE-26"""
    before = contents()

    assert photos() == 0

    assert before.items() <= contents().items()
    record = records()[GIRAFFE]
    assert record["author"] == "Ada Exemple"
    assert record["license"] == "CC BY-SA 4.0"
    assert record["license_url"] == "https://creativecommons.org/licenses/by-sa/4.0"
    assert record["page_url"] == "https://commons.wikimedia.org/wiki/File:Girafe.jpg"
    assert (record["width"], record["height"]) == (960, 720)
    with Image.open(config.PUBLISHED_DIRECTORY / "photos" / f"{GIRAFFE}.webp") as copy:
        assert (copy.format, copy.size) == ("WEBP", (960, 720))
        assert not copy.getexif()
    assert copies() == {GIRAFFE, HERON}
    attribution = (config.PUBLISHED_DIRECTORY / "ATTRIBUTION.md").read_text(encoding="utf-8")
    assert "Wikimedia Commons" in attribution
    assert "Mérimée" in attribution


@pytest.mark.parametrize(
    ("content", "size"),
    [
        (image(1280, 1920), (640, 960)),
        (image(700, 500), (700, 500)),
        (image(1280, 960, orientation=6), (720, 960)),
        (image(1280, 960, "PNG"), (960, 720)),
    ],
    ids=["portrait", "never enlarged", "turned upright", "png"],
)
def test_a_copy_keeps_the_proportions(
    web: FakeCommons, content: bytes, size: tuple[int, int]
) -> None:
    """AC-PIPE-26"""
    web.add("Girafe.jpg", content)

    assert photos() == 0

    assert (records()[GIRAFFE]["width"], records()[GIRAFFE]["height"]) == size


@pytest.mark.parametrize(
    ("info", "reason"),
    [
        ({"metadata": {"LicenseShortName": "CC BY-NC 4.0"}}, "license not accepted (CC BY-NC 4.0)"),
        ({"metadata": {"LicenseShortName": ""}}, "license not accepted (none)"),
        ({"metadata": {"LicenseUrl": "https://example.org"}}, "no address for its license"),
        ({"metadata": {"Artist": ""}}, "no author to credit"),
        ({"mime": "image/svg+xml"}, "not a photo (image/svg+xml)"),
        ({"width": 599, "height": 400}, "too small (599 x 400)"),
    ],
)
def test_a_photo_that_cannot_be_published_is_left_out(
    web: FakeCommons,
    capsys: pytest.CaptureFixture[str],
    info: dict[str, Any],
    reason: str,
) -> None:
    """AC-PIPE-27"""
    web.add("Girafe.jpg", **info)

    assert photos() == 0

    assert records().keys() == copies() == {HERON}
    assert f"Girafe.jpg: {reason}" in capsys.readouterr().out


@pytest.mark.parametrize("license_", ["CC0", "Public domain", "CC BY 2.0", "CC BY-SA 3.0 de"])
def test_the_accepted_licenses(web: FakeCommons, license_: str) -> None:
    """AC-PIPE-27"""
    free = license_ in ("CC0", "Public domain")
    web.add(
        "Girafe.jpg", metadata={"LicenseShortName": license_} | ({"Artist": ""} if free else {})
    )

    assert photos() == 0

    record = records()[GIRAFFE]
    assert record["license"] == license_
    assert (record["author"] is None) == free
    assert (record["license_url"] is None) == (license_ == "Public domain")


def test_a_monument_without_a_file_has_no_photo(
    web: FakeCommons, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-PIPE-27"""
    web.images = web.images[:1]
    del web.files["Girafe.jpg"]

    assert photos() == 0

    output = capsys.readouterr().out
    assert "Girafe.jpg: no longer on Commons" in output
    assert "no image on Wikidata" in output
    assert records() == {}


def test_a_renamed_file_is_followed(web: FakeCommons) -> None:
    web.add("Girafe assise.jpg")
    web.redirects = {"Girafe.jpg": "Girafe assise.jpg"}

    assert photos() == 0

    assert records()[GIRAFFE]["file"] == "Girafe assise.jpg"


def test_an_excluded_photo_leaves(web: FakeCommons) -> None:
    """AC-PIPE-28"""
    photos()
    exclude("Girafe.jpg")

    assert photos() == 0

    assert records().keys() == copies() == {HERON}


def test_an_excluded_photo_gives_way_to_the_next_one(web: FakeCommons) -> None:
    """AC-PIPE-28"""
    web.add("Girafe_debout.jpg")
    web.images.insert(0, ("Q3", "PA99000001", "Girafe%20debout.jpg"))
    web.add("Girafe debout.jpg")
    photos()
    assert records()[GIRAFFE]["file"] == "Girafe.jpg"
    exclude("Girafe.jpg")

    assert photos() == 0

    assert records()[GIRAFFE]["file"] == "Girafe debout.jpg"


def test_unchanged_photos_are_not_downloaded_again(web: FakeCommons) -> None:
    """AC-PIPE-29"""
    photos()
    first = contents()
    web.downloads.clear()

    assert photos() == 0

    assert web.downloads == []
    assert contents() == first


def test_a_new_version_of_a_photo_is_downloaded(web: FakeCommons) -> None:
    """AC-PIPE-29"""
    photos()
    web.downloads.clear()
    web.add("Girafe.jpg", image(1280, 1280), sha1="another")

    assert photos() == 0

    assert web.downloads == ["Girafe.jpg"]
    assert records()[GIRAFFE]["height"] == 960


@pytest.mark.parametrize("url", [ENDPOINT, API, "https://upload.wikimedia.org/Heron.jpg"])
def test_a_failed_request_changes_nothing(
    web: FakeCommons, capsys: pytest.CaptureFixture[str], url: str
) -> None:
    """AC-PIPE-29"""
    photos()
    web.add("Girafe.jpg", sha1="another")
    web.add("Heron.jpg", sha1="another")
    first = contents()
    web.failures[url] = [httpx2.Response(404)]

    assert photos() == 1

    assert capsys.readouterr().err.startswith("lieudit photos: ")
    assert contents() == first


@pytest.mark.parametrize(
    "refusal",
    [
        httpx2.Response(503),
        httpx2.Response(429, headers={"Retry-After": "7"}),
        httpx2.Response(200, content=b"{"),
    ],
    ids=["503", "429", "truncated"],
)
def test_a_request_refused_for_a_moment_is_sent_again(
    web: FakeCommons, refusal: httpx2.Response
) -> None:
    """AC-PIPE-29"""
    web.failures[API] = [refusal]

    assert photos() == 0
    assert copies() == {GIRAFFE, HERON}


def test_an_answer_never_readable_is_a_failure(
    web: FakeCommons, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-PIPE-29"""
    web.failures[API] = [httpx2.Response(200, content=b"{") for _ in range(3)]

    assert photos() == 1
    assert "unreadable answer of commons.wikimedia.org" in capsys.readouterr().err


def test_an_unreadable_image_is_a_failure(
    web: FakeCommons, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-PIPE-29"""
    web.add("Girafe.jpg", b"not an image")

    assert photos() == 1
    assert capsys.readouterr().err == "lieudit photos: Girafe.jpg: unreadable image\n"


def test_the_photos_of_the_other_districts_are_kept(web: FakeCommons) -> None:
    web.images.append(("Q4", "PA99000003", "Autre.jpg"))
    web.add("Autre.jpg")
    photos("paris-06")
    other = records()[OTHER_DISTRICT]

    assert photos() == 0

    assert records()[OTHER_DISTRICT] == other
    assert copies() == {GIRAFFE, HERON, OTHER_DISTRICT}


def test_a_district_without_a_monument_has_no_photo(
    web: FakeCommons, capsys: pytest.CaptureFixture[str]
) -> None:
    assert photos("paris-07") == 1
    assert capsys.readouterr().err == "lieudit photos: no published monument in paris-07\n"


@pytest.mark.parametrize(
    ("html", "text"),
    [
        ('<a href="x">Ada</a> <b>Exemple</b>', "Ada Exemple"),
        ("Ada<br>Exemple &amp; fils", "Ada Exemple & fils"),
        ('Inconnu<span style="display: none;">Unknown <i>author</i><br></span>.', "Inconnu."),
        ("<script>alert(1)</script>Ada", "Ada"),
        ("<p></p>", ""),
    ],
)
def test_an_author_is_plain_text(html: str, text: str) -> None:
    """AC-PIPE-31"""
    assert plain_text(html) == text


def test_the_credit_asked_by_the_author_comes_first(web: FakeCommons) -> None:
    """AC-PIPE-31"""
    web.add("Girafe.jpg", metadata={"Attribution": "<i>Ada</i> / Atelier"})

    photos()

    assert records()[GIRAFFE]["author"] == "Ada / Atelier"


def test_the_contact_sheet_shows_the_photos_and_escapes_the_texts(web: FakeCommons) -> None:
    web.images = web.images[:1]
    web.add("Girafe.jpg", metadata={"Attribution": "Ada &lt;script&gt;"})

    photos()

    sheet = (config.PHOTO_SHEETS_DIRECTORY / "paris-05.html").read_text(encoding="utf-8")
    assert f"{GIRAFFE}.webp" in sheet
    assert "Ada &lt;script&gt;, CC BY-SA 4.0" in sheet
    assert "<script" not in sheet
    assert f"Nom &lt;{HERON}&gt;: no image on Wikidata" in sheet
