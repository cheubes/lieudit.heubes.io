"""What the verifier agents read, and what they write: the fact verifier and the memorial one."""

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
    UNCERTAIN = "uncertain"


class MemorialVerdict(StrEnum):
    COMPLIANT = "compliant"
    NOT_COMPLIANT = "not-compliant"
    UNCERTAIN = "uncertain"


PASSED = (Verdict.SUPPORTED, MemorialVerdict.COMPLIANT)
DOUBTED = (Verdict.UNCERTAIN, MemorialVerdict.UNCERTAIN)


class Judgment(Model):
    model_config = ConfigDict(strict=True)

    index: int
    verdict: Verdict
    reason: str


class MemorialJudgment(Model):
    model_config = ConfigDict(strict=True)

    index: int
    verdict: MemorialVerdict
    reason: str


class VerifierOutput(Model):
    key: str
    judgments: tuple[Judgment, ...]


class MemorialVerifierOutput(Model):
    key: str
    judgments: tuple[MemorialJudgment, ...]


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


def memorial_item(key: str, output: WriterOutput, data: Mapping[str, object]) -> dict[str, object]:
    """The memorial verifier judges the tone of each text, with every fact of the place."""
    place = cast(Mapping[str, str | None], data["place"])
    facts = [
        {"source": fact["id"].split("/")[1], "kind": fact["kind"], "text": fact["text"]}
        for fact in cast(Sequence[Mapping[str, str]], data["facts"])
    ]
    items = [{"index": TEASER, "sentence": output.teaser}] + [
        {"index": index, "sentence": sentence.text}
        for index, sentence in enumerate(output.sentences)
    ]
    return {
        "key": key,
        "place": place["name"],
        "address": place["address"],
        "facts": facts,
        "items": items,
    }


def read_judgments(row_json: str, output: WriterOutput) -> tuple[Judgment, ...] | None:
    """The judgments of a story, or nothing unless there is exactly one for each text."""
    try:
        judgments = VerifierOutput.model_validate_json(row_json, strict=True).judgments
    except ValidationError:
        return None
    return judgments if covers_every_text(judgments, output) else None


def read_memorial_judgments(
    row_json: str, output: WriterOutput
) -> tuple[MemorialJudgment, ...] | None:
    try:
        judgments = MemorialVerifierOutput.model_validate_json(row_json, strict=True).judgments
    except ValidationError:
        return None
    return judgments if covers_every_text(judgments, output) else None


def covers_every_text(
    judgments: Sequence[Judgment | MemorialJudgment], output: WriterOutput
) -> bool:
    expected = [TEASER, *range(len(output.sentences))]
    return sorted(judgment.index for judgment in judgments) == expected


def rejection_reasons(judgments: Sequence[Judgment | MemorialJudgment]) -> list[str]:
    """Every judgment that did not pass, when one of them rejects the story; else nothing."""
    if all(judgment.verdict in PASSED + DOUBTED for judgment in judgments):
        return []
    return [describe(judgment) for judgment in judgments if judgment.verdict not in PASSED]


def doubts(judgments: Sequence[Judgment | MemorialJudgment]) -> list[str]:
    return [describe(judgment) for judgment in judgments if judgment.verdict in DOUBTED]


def describe(judgment: Judgment | MemorialJudgment) -> str:
    place = "teaser" if judgment.index == TEASER else f"sentence {judgment.index}"
    return f"{place}: {judgment.verdict}: {judgment.reason}"
