import csv
import logging
import tempfile
from collections.abc import Iterable
from pathlib import Path

import httpx2
from pydantic import TypeAdapter

from lieudit_pipeline import config
from lieudit_pipeline.models import ManifestEntry
from lieudit_pipeline.sources.base import Adapter, SourceFormatError

logger = logging.getLogger(__name__)

MANIFEST = TypeAdapter(dict[str, ManifestEntry])


def create_client() -> httpx2.Client:
    return httpx2.Client(
        headers={"User-Agent": config.USER_AGENT},
        timeout=config.DOWNLOAD_TIMEOUT_SECONDS,
        follow_redirects=True,
    )


def read_manifest(raw_directory: Path) -> dict[str, ManifestEntry]:
    path = raw_directory / "manifest.json"
    return MANIFEST.validate_json(path.read_bytes()) if path.exists() else {}


def fetch_sources(
    adapters: Iterable[Adapter], client: httpx2.Client, raw_directory: Path
) -> list[str]:
    """Download each source, and return the IDs of those that failed."""
    failed = []
    for adapter in adapters:
        source_id = adapter.source.id
        try:
            _fetch_source(adapter, client, raw_directory)
        except (httpx2.HTTPError, csv.Error, ValueError) as error:
            logger.error("%s: %s", source_id, str(error) or type(error).__name__)
            failed.append(source_id)
    return failed


def _fetch_source(adapter: Adapter, client: httpx2.Client, raw_directory: Path) -> None:
    source_directory = raw_directory / adapter.source.id
    source_directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".partial-", dir=source_directory) as partial:
        staging = Path(partial) / "new"
        staging.mkdir()
        logger.info("%s: downloading", adapter.source.id)
        entry = adapter.download(client, staging)
        count = sum(1 for _ in adapter.records(staging))
        if count == 0:
            raise SourceFormatError("no record")

        directory = entry.directory(raw_directory)
        if directory.exists():
            directory.rename(Path(partial) / "replaced")
        staging.rename(directory)
        _write_manifest(raw_directory, {**read_manifest(raw_directory), entry.source_id: entry})
        logger.info("%s: %d records in %s", adapter.source.id, count, directory)


def _write_manifest(raw_directory: Path, manifest: dict[str, ManifestEntry]) -> None:
    ordered = dict(sorted(manifest.items()))
    temporary = raw_directory / "manifest.json.partial"
    temporary.write_bytes(MANIFEST.dump_json(ordered, indent=2) + b"\n")
    temporary.replace(raw_directory / "manifest.json")
