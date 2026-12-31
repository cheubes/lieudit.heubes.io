"""Photos of the monuments: their file names on Wikidata, their credits and their images on
Wikimedia Commons (ADR-0080). Read by `lieudit photos`, not by `fetch`."""

import logging
import re
import time
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from html.parser import HTMLParser
from itertools import batched
from typing import Any
from urllib.parse import unquote

import httpx2

from lieudit_pipeline.models import License, Source
from lieudit_pipeline.sources.wikidata import (
    ATTEMPTS,
    ENDPOINT,
    ENTITY_PREFIX,
    TRANSIENT_STATUSES,
)

logger = logging.getLogger(__name__)

API = "https://commons.wikimedia.org/w/api.php"
FILE_PATH = "/Special:FilePath/"
FILES_PER_REQUEST = 50
# One of the widths that Commons keeps ready.
DOWNLOAD_WIDTH = 1280
PAUSE_SECONDS = 1.0
RETRY_DELAY_SECONDS = 15.0

# The best rank only: a Paris monument by its Mérimée reference, and its image.
IMAGES_QUERY = """\
SELECT DISTINCT ?item ?reference ?image WHERE {
  ?item wdt:P131/wdt:P131* wd:Q90 ; wdt:P380 ?reference ; wdt:P18 ?image .
}"""

SOURCE = Source(
    id="wikimedia-commons",
    name_fr="Wikimedia Commons",
    name_en="Wikimedia Commons",
    publisher="Wikimedia",
    license=License.PER_PHOTO,
    record_url_template="https://commons.wikimedia.org/wiki/File:{id}",
    dataset_url="https://commons.wikimedia.org/",
)


class CommonsError(ValueError):
    """An answer that cannot be read, several times in a row."""


@dataclass(frozen=True)
class CommonsFile:
    """What Commons says of a file. The texts are written by anyone (ADR-0014)."""

    name: str
    page_url: str
    download_url: str
    mime: str
    width: int
    height: int
    sha1: str
    author: str | None
    license: str
    license_url: str | None


def fetch_images(client: httpx2.Client) -> dict[str, list[str]]:
    """The files of each monument, by Mérimée reference, always in the same order."""
    request = client.build_request(
        "POST",
        ENDPOINT,
        data={"query": IMAGES_QUERY},
        headers={"Accept": "application/sparql-results+json"},
    )
    rows = send(client, request, lambda response: response.json()["results"]["bindings"])
    images: defaultdict[str, list[tuple[str, str]]] = defaultdict(list)
    for row in rows:
        item = row["item"]["value"].removeprefix(ENTITY_PREFIX)
        name = unquote(row["image"]["value"].split(FILE_PATH, 1)[1])
        images[row["reference"]["value"]].append((item, normalize_file_name(name)))
    return {reference: [name for _, name in sorted(found)] for reference, found in images.items()}


def fetch_files(client: httpx2.Client, names: Iterable[str]) -> dict[str, CommonsFile]:
    """The files that still exist, by the name asked for."""
    files: dict[str, CommonsFile] = {}
    for batch in batched(sorted(set(names)), FILES_PER_REQUEST, strict=False):
        files |= _fetch_batch(client, batch)
    return files


def _fetch_batch(client: httpx2.Client, names: Sequence[str]) -> dict[str, CommonsFile]:
    request = client.build_request(
        "POST",
        API,
        data={
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "redirects": "1",
            "titles": "|".join(f"File:{name}" for name in names),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|sha1|extmetadata",
            "iiurlwidth": str(DOWNLOAD_WIDTH),
            "iiextmetadatafilter": "Artist|Attribution|LicenseShortName|LicenseUrl",
        },
    )
    query = send(client, request, lambda response: response.json()["query"])
    # A file renamed on Commons answers under its new title.
    renamed = {
        entry["from"]: entry["to"]
        for step in ("normalized", "redirects")
        for entry in query.get(step, [])
    }
    pages = {page["title"]: page for page in query["pages"]}
    files = {}
    for name in names:
        title = f"File:{name}"
        for _ in range(2):
            title = renamed.get(title, title)
        page = pages[title]
        if "missing" not in page:
            files[name] = read_file(page)
    return files


def read_file(page: dict[str, Any]) -> CommonsFile:
    [info] = page["imageinfo"]
    metadata = {name: str(entry["value"]) for name, entry in info["extmetadata"].items()}
    author = plain_text(metadata.get("Attribution", "")) or plain_text(metadata.get("Artist", ""))
    return CommonsFile(
        name=page["title"].removeprefix("File:"),
        page_url=info["descriptionurl"],
        download_url=info["thumburl"],
        mime=info["mime"],
        width=info["width"],
        height=info["height"],
        sha1=info["sha1"],
        author=author or None,
        license=metadata.get("LicenseShortName", ""),
        license_url=metadata.get("LicenseUrl"),
    )


def download_image(client: httpx2.Client, file: CommonsFile) -> bytes:
    return send(client, client.build_request("GET", file.download_url), read_content)


def read_content(response: httpx2.Response) -> bytes:
    return response.content


def send[Result](
    client: httpx2.Client, request: httpx2.Request, read: Callable[[httpx2.Response], Result]
) -> Result:
    """One request at a time, sent again when the server refuses it for a moment."""
    for attempt in range(1, ATTEMPTS + 1):
        time.sleep(PAUSE_SECONDS)
        delay = RETRY_DELAY_SECONDS
        try:
            return read(client.send(request).raise_for_status())
        except (httpx2.HTTPStatusError, httpx2.TransportError, ValueError, KeyError) as error:
            reason = type(error).__name__
            if isinstance(error, httpx2.HTTPStatusError):
                if error.response.status_code not in TRANSIENT_STATUSES:
                    raise
                reason = f"HTTP {error.response.status_code}"
                asked = error.response.headers.get("Retry-After", "")
                delay = float(asked) if asked.isdecimal() else delay
            if attempt == ATTEMPTS:
                if isinstance(error, httpx2.HTTPError):
                    raise
                raise CommonsError(f"unreadable answer of {request.url.host}") from error
            logger.warning("%s: %s, attempt %d", request.url.host, reason, attempt)
            time.sleep(delay)
    raise AssertionError("unreachable")


def normalize_file_name(name: str) -> str:
    return name.replace("_", " ").strip()


# Texts


class _TextReader(HTMLParser):
    """The visible text of a fragment of HTML."""

    VOID = frozenset({"br", "hr", "img", "wbr"})
    BLOCKS = frozenset({"br", "div", "li", "p", "td", "tr"})
    HIDDEN_STYLE = re.compile(r"display:\s*none")

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden_depth = 0

    def handle_starttag(self, tag: str, attributes: list[tuple[str, str | None]]) -> None:
        if tag in self.BLOCKS and not self.hidden_depth:
            self.parts.append(" ")
        if tag in self.VOID:
            return
        hidden = tag in {"script", "style"} or self.HIDDEN_STYLE.search(
            dict(attributes).get("style") or ""
        )
        if self.hidden_depth or hidden:
            self.hidden_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if self.hidden_depth and tag not in self.VOID:
            self.hidden_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self.hidden_depth:
            self.parts.append(data)


def plain_text(html: str) -> str:
    reader = _TextReader()
    reader.feed(html)
    reader.close()
    return " ".join("".join(reader.parts).split())
