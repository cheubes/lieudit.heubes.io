import hashlib
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import httpx2

from lieudit_pipeline.models import ManifestEntry, ManifestFile, Source


class SourceFormatError(ValueError):
    """The content of a source is not what its adapter reads."""


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    record_id: str
    fields: Mapping[str, object]


class Adapter(Protocol):
    @property
    def source(self) -> Source: ...

    def download(self, client: httpx2.Client, destination: Path) -> ManifestEntry: ...

    def records(self, directory: Path) -> Iterator[SourceRecord]: ...


def save_response(
    client: httpx2.Client, request: httpx2.Request, destination: Path
) -> ManifestFile:
    digest = hashlib.sha256()
    response = client.send(request, stream=True)
    try:
        response.raise_for_status()
        with destination.open("wb") as file:
            for chunk in response.iter_bytes():
                digest.update(chunk)
                file.write(chunk)
    finally:
        response.close()
    return ManifestFile(name=destination.name, url=str(request.url), sha256=digest.hexdigest())


def manifest_entry(source: Source, files: Iterable[ManifestFile]) -> ManifestEntry:
    return ManifestEntry(
        source_id=source.id,
        retrieved_at=datetime.now(UTC).replace(microsecond=0),
        license=source.license,
        files=tuple(files),
    )


def require_fields(source: Source, expected: Iterable[str], present: Iterable[str]) -> None:
    missing = sorted(set(expected) - set(present))
    if missing:
        raise SourceFormatError(f"missing fields: {', '.join(missing)}")
