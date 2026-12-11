"""What a verifier agent reads, and what it writes."""

from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import cast

from pydantic import ConfigDict, ValidationError

from lieudit_pipeline.llm.checks import TEASER
from lieudit_pipeline.llm.writer import WriterOutput
from lieudit_pipeline.models import Model


class Verdict(StrEnum):
    SUPPORTED = "supported"
    PARTLY_SUPPORTED = "partly-supported"
    NOT_SUPPORTED = "not-supported"


class Judgment(Model):
    model_config = ConfigDict(strict=True)

    index: int
    verdict: Verdict
    reason: str


class VerifierOutput(Model):
    key: str
    judgments: tuple[Judgment, ...]


def verification_item(
    key: str,
    output: WriterOutput,
    data: Mapping[str, object],
    names_to_check: Mapping[int, Sequence[str]],
) -> dict[str, object]:
    place = cast(Mapping[str, str | None], data["place"])
    facts = {
        # A fact is named <place>/<source>/<number>.
        fact["id"]: {
            "source": fact["id"].split("/")[1],
            "kind": fact["kind"],
            "text": fact["text"],
        }
        for fact in cast(Sequence[Mapping[str, str]], data["facts"])
    }
    texts = [(TEASER, output.teaser, list(facts))] + [
        (index, sentence.text, list(sentence.fact_ids))
        for index, sentence in enumerate(output.sentences)
    ]
    items = []
    for index, text, cited in texts:
        item = {"index": index, "sentence": text, "facts": [facts[name] for name in cited]}
        if names := names_to_check.get(index):
            item["names_to_check"] = list(names)
        items.append(item)
    return {"key": key, "place": place["name"], "address": place["address"], "items": items}


def read_judgments(row_json: str, output: WriterOutput) -> tuple[Judgment, ...] | None:
    """The judgments of a story, or nothing unless there is exactly one for each text."""
    try:
        judgments = VerifierOutput.model_validate_json(row_json, strict=True).judgments
    except ValidationError:
        return None
    expected = [TEASER, *range(len(output.sentences))]
    return judgments if sorted(judgment.index for judgment in judgments) == expected else None


def rejection_reasons(judgments: Sequence[Judgment]) -> list[str]:
    return [
        f"{'teaser' if judgment.index == TEASER else f'sentence {judgment.index}'}: "
        f"{judgment.verdict}: {judgment.reason}"
        for judgment in judgments
        if judgment.verdict != Verdict.SUPPORTED
    ]
