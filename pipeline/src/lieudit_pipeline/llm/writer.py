"""What a writer agent reads, and what it writes."""

import hashlib
import json
from collections.abc import Iterable

from pydantic import ConfigDict

from lieudit_pipeline import config
from lieudit_pipeline.models import Fact, Language, Model, Place, Theme


class Sentence(Model):
    model_config = ConfigDict(strict=True)

    text: str
    fact_ids: tuple[str, ...]


class WriterOutput(Model):
    key: str
    teaser: str
    sentences: tuple[Sentence, ...]
    paragraph_breaks: tuple[int, ...]
    themes: tuple[Theme, ...]


def district_name(district: str) -> str:
    number = int(district.removeprefix("paris-"))
    return f"{number}{'er' if number == 1 else 'e'} arrondissement"


def data_block(place: Place, facts: Iterable[Fact]) -> dict[str, object]:
    block: dict[str, object] = {
        "place": {
            "id": place.id,
            "kind": place.kind.value,
            "name": place.name,
            "district": district_name(place.district),
            "address": place.address,
        },
        "facts": [
            {"id": fact.id, "kind": fact.kind.value, "date": fact.date, "text": fact.text}
            for fact in facts
        ],
    }
    if place.memorial:
        block["memorial"] = True
    return block


def input_hash(data: object, language: Language) -> str:
    """Identifies what a story was written from: when it changes, the story is stale."""
    canonical = json.dumps(
        {
            "data": data,
            "language": language,
            "model": config.WRITER_MODEL,
            "prompt": config.WRITER_PROMPT,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode()).hexdigest()
