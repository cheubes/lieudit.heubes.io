import re
from collections.abc import Iterable
from importlib.resources import files

from lieudit_pipeline.build.text import fold
from lieudit_pipeline.models import Fact, Theme
from lieudit_pipeline.sources.base import SourceRecord

PERIODS = frozenset({"Seconde Guerre mondiale", "Première Guerre mondiale", "Libération de Paris"})
HONORED = frozenset(
    {
        "les victimes civiles de guerre",
        "les Morts pour la France",
        "les victimes du terrorisme",
        "les victimes d'accidents et catastrophes",
        "les Justes parmi les Nations",
    }
)


def read_terms() -> re.Pattern[str]:
    text = files("lieudit_pipeline").joinpath("prompts/memorial-terms.txt").read_text("utf-8")
    return re.compile(rf"\b(?:{'|'.join(text.split('\n')[:-1])})\b")


TERMS = read_terms()


def is_memorial_plaque(record: SourceRecord) -> bool:
    """Whether the city itself files the plaque under a war, an attack or its victims."""
    fields = record.fields
    return not PERIODS.isdisjoint({fields["periode_1"], fields["periode_2"]}) or (
        not HONORED.isdisjoint({fields["objet_1"], fields["objet_2"]})
    )


def is_memorial(facts: Iterable[Fact], themes: Iterable[Theme] = ()) -> bool:
    return Theme.WAR_AND_RESISTANCE in themes or any(
        TERMS.search(fold(fact.text)) for fact in facts
    )
