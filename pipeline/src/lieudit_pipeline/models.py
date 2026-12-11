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


class PlaceKind(StrEnum):
    MONUMENT = "monument"
    PLAQUE = "plaque"
    STREET = "street"


class FactKind(StrEnum):
    NAME = "name"
    FORMER_NAME = "former-name"
    NAME_ORIGIN = "name-origin"
    CONSTRUCTION = "construction"
    AUTHOR = "author"
    PROTECTION = "protection"
    EVENT = "event"
    PERSON = "person"
    INSCRIPTION = "inscription"
    HISTORY = "history"
    DESCRIPTION = "description"
    DEMOLITION = "demolition"
    OTHER = "other"


class Theme(StrEnum):
    ARCHITECTURE = "architecture"
    PEOPLE = "people"
    ARTS_AND_LETTERS = "arts-and-letters"
    SCIENCE = "science"
    POLITICS_AND_REVOLUTION = "politics-and-revolution"
    WAR_AND_RESISTANCE = "war-and-resistance"
    WOMEN = "women"
    RELIGION = "religion"
    WORK_AND_INDUSTRY = "work-and-industry"
    STREETS_AND_NAMES = "streets-and-names"
    VANISHED = "vanished"


class Language(StrEnum):
    FRENCH = "fr"
    ENGLISH = "en"


class StoryStatus(StrEnum):
    VERIFIED = "verified"
    REJECTED = "rejected"
    UNWRITTEN = "unwritten"


class Fact(Model):
    id: str
    place_id: str
    kind: FactKind
    text: str
    date: str | None
    narrative: bool
    source_id: str
    source_record_id: str
    source_url: str
    retrieved_at: AwareDatetime


class Place(Model):
    id: str
    kind: PlaceKind
    name: str
    lat: float
    lon: float
    district: str
    address: str | None
    themes: tuple[Theme, ...]
    sources: tuple[str, ...]
    eligible: bool
    memorial: bool


class DroppedRecord(Model):
    source_id: str
    record_id: str
    reason: str
