from datetime import date
from pathlib import Path

import yaml
from pydantic import TypeAdapter

from lieudit_pipeline.models import Model


class NameCorrection(Model):
    """A name that a source gets wrong, corrected with the maintainer's approval (ADR-0061)."""

    place_id: str
    name: str
    reason: str
    date: date


CORRECTIONS = TypeAdapter(list[NameCorrection])


def read_name_corrections(path: Path) -> dict[str, str]:
    """The corrected names, by place ID."""
    if not path.exists():
        return {}
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return {
        correction.place_id: correction.name for correction in CORRECTIONS.validate_python(entries)
    }
