import csv
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import httpx2

from lieudit_pipeline.models import License, ManifestEntry, Source
from lieudit_pipeline.sources.base import (
    SourceFormatError,
    SourceRecord,
    manifest_entry,
    require_fields,
    save_response,
)

PORTAL = "https://opendata.paris.fr"


def paris_source(source_id: str, name_fr: str, name_en: str, dataset: str) -> Source:
    return Source(
        id=source_id,
        name_fr=name_fr,
        name_en=name_en,
        publisher="Ville de Paris",
        license=License.ODBL,
        record_url_template=None,
        dataset_url=f"{PORTAL}/explore/dataset/{dataset}/",
    )


@dataclass(frozen=True)
class OpendatasoftAdapter:
    """A dataset of opendata.paris.fr, exported whole."""

    source: Source
    dataset: str
    format: Literal["csv", "geojson"]
    identifier: str
    fields: tuple[str, ...]

    @property
    def url(self) -> str:
        return f"{PORTAL}/api/explore/v2.1/catalog/datasets/{self.dataset}/exports/{self.format}"

    def download(self, client: httpx2.Client, destination: Path) -> ManifestEntry:
        request = client.build_request("GET", self.url)
        file = save_response(client, request, destination / self._file_name)
        return manifest_entry(self.source, [file])

    def records(self, directory: Path) -> Iterator[SourceRecord]:
        path = directory / self._file_name
        rows = self._csv_rows(path) if self.format == "csv" else self._geojson_rows(path)
        for row in rows:
            require_fields(self.source, (self.identifier, *self.fields), row)
            yield SourceRecord(
                source_id=self.source.id,
                record_id=str(row[self.identifier]),
                fields={name: row[name] for name in self.fields},
            )

    @property
    def _file_name(self) -> str:
        return f"{self.dataset}.{self.format}"

    def _csv_rows(self, path: Path) -> Iterator[dict[str, object]]:
        with path.open(encoding="utf-8-sig", newline="") as file:
            yield from csv.DictReader(file, delimiter=";")

    def _geojson_rows(self, path: Path) -> Iterator[dict[str, object]]:
        collection = json.loads(path.read_bytes())
        if not isinstance(collection, dict) or "features" not in collection:
            raise SourceFormatError("not a GeoJSON feature collection")
        for feature in collection["features"]:
            yield {**feature["properties"], "geometry": feature["geometry"]}
