import re

from lieudit_pipeline.build.text import normalize_spaces

ABBREVIATIONS = (
    "apr",
    "arr",
    "art",
    "av",
    "bd",
    "boul",
    "cad",
    "cf",
    "déc",
    "env",
    "J.-C",
    "M",
    "Mgr",
    "MM",
    "Mme",
    "mun",
    "n°",
    "p",
    "pl",
    "St",
    "Ste",
    "vol",
)
SENTENCE_END = re.compile(r"[.!?…]\s+(?=[A-ZÀ-ÖØ-Þ0-9\"«“])")
ABBREVIATION_END = re.compile(
    rf"(?:^|[\s(\-'\u2019])(?:(?i:{'|'.join(map(re.escape, ABBREVIATIONS))})|[A-ZÀ-ÖØ-Þ])\.$"
)


def split_sentences(text: object) -> list[str]:
    normalized = normalize_spaces(text)
    sentences = []
    start = 0
    for end in SENTENCE_END.finditer(normalized):
        sentence = normalized[start : end.start() + 1]
        if not ABBREVIATION_END.search(sentence):
            sentences.append(sentence)
            start = end.end()
    if rest := normalized[start:]:
        sentences.append(rest)
    return sentences
