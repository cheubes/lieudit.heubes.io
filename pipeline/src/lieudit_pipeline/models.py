from enum import StrEnum
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, ConfigDict


class License(StrEnum):
    CC0 = "CC0 1.0"
    LICENCE_OUVERTE = "Licence Ouverte 2.0"
    ODBL = "ODbL 1.0"
    # In French, like the names of the sources in ATTRIBUTION.md.
    PER_PHOTO = "propre à chaque photo"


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
    NAMESAKE = "namesake"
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
    NEEDS_REVIEW = "needs-review"
    REJECTED = "rejected"
    UNWRITTEN = "unwritten"


class Sentence(Model):
    model_config = ConfigDict(strict=True)

    text: str
    fact_ids: tuple[str, ...]


class Story(Model):
    """The text of one place in one language, once the agents accepted or doubted it."""

    place_id: str
    lang: Language
    teaser: str
    sentences: tuple[Sentence, ...]
    paragraph_breaks: tuple[int, ...]
    themes: tuple[Theme, ...]
    model: str
    verifier_model: str
    prompt_version: str
    verifier_prompt_version: str
    # Null for a story that is not memorial (ADR-0069).
    memorial_verifier_prompt_version: str | None
    input_hash: str
    generated_at: str
    status: StoryStatus
    attempts: int
    run_id: str

    @property
    def key(self) -> str:
        return f"{self.place_id}--{self.lang}"

    @property
    def body(self) -> str:
        """The sentences, with a blank line before each paragraph after the first."""
        text = self.sentences[0].text
        for index, sentence in enumerate(self.sentences[1:], start=1):
            text += ("\n\n" if index in self.paragraph_breaks else " ") + sentence.text
        return text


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


class Photo(Model):
    """The reduced copy of a photo of Wikimedia Commons, with its credit (ADR-0080)."""

    place_id: str
    file: str
    page_url: str
    author: str | None
    license: str
    license_url: str | None
    width: int
    height: int
    source_sha1: str
    copy_sha256: str
    retrieved_at: AwareDatetime


class DroppedRecord(Model):
    source_id: str
    record_id: str
    reason: str
