from enum import StrEnum
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, ConfigDict


class License(StrEnum):
    CC0 = "CC0 1.0"
    LICENCE_OUVERTE = "Licence Ouverte 2.0"
    ODBL = "ODbL 1.0"


class Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Source(Model):
    id: str
    name_fr: str
    name_en: str
    publisher: str
    license: License
    record_url_template: str | None
    dataset_url: str


class ManifestFile(Model):
    name: str
    url: str
    sha256: str


class ManifestEntry(Model):
    source_id: str
    retrieved_at: AwareDatetime
    license: License
    files: tuple[ManifestFile, ...]

    def directory(self, raw_directory: Path) -> Path:
        return raw_directory / self.source_id / self.retrieved_at.date().isoformat()
