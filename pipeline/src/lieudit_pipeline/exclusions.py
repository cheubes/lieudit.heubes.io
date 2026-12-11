from datetime import date
from pathlib import Path

import yaml
from pydantic import TypeAdapter

from lieudit_pipeline.models import Model


class Exclusion(Model):
    place_id: str
    reason: str
    date: date


EXCLUSIONS = TypeAdapter(list[Exclusion])


def read_excluded_places(path: Path) -> frozenset[str]:
    if not path.exists():
        return frozenset()
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return frozenset(exclusion.place_id for exclusion in EXCLUSIONS.validate_python(entries))
