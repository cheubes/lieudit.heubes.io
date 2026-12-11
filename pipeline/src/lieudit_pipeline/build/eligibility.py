from collections.abc import Iterable

from lieudit_pipeline import config
from lieudit_pipeline.models import Fact


def has_enough_facts(facts: Iterable[Fact]) -> bool:
    narrative_characters = sum(len(fact.text) for fact in facts if fact.narrative)
    return narrative_characters >= config.MINIMUM_NARRATIVE_CHARACTERS
