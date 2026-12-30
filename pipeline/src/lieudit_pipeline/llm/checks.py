"""What code can check in a story before an agent verifies it."""

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from typing import cast

from lieudit_pipeline import config
from lieudit_pipeline.build.text import fold
from lieudit_pipeline.llm.prompts import forbidden_phrases
from lieudit_pipeline.llm.writer import WriterOutput
from lieudit_pipeline.models import Language

TEASER = -1

QUOTE = re.compile(r'"([^"]+)"|«([^»]+)»|“([^”]+)”')
CAPITALIZED = re.compile(r"(?<!\w)[A-ZÀ-ÖØ-Þ][\w-]*")
SENTENCE_START = re.compile(r"(?:^|[.!?…]\s+)\W*$")
SENTENCE_BREAK = re.compile(r"(\w+)[.!?…]\s+(?=[A-ZÀ-ÖØ-Þ])")
SENTENCE_END = re.compile(r"[.!?…][\"»”)]*$")
# An emptied quote and its translation, which the English stories give in parentheses.
TRANSLATED_QUOTE = re.compile(r'""\s*\([^()]*\)')
# Lowercase abbreviations that a capitalized word can follow: "no. 5 Rue", "St. Paul".
ABBREVIATIONS = frozenset("av bd cf dr mgr mlle mme mr mrs no nos st ste vol".split())  # noqa: SIM905

GROUPED_NUMBER = re.compile(r"(?<!\d)\d{1,3}(?:[\s,.]\d{3})+(?!\d)")
ROMAN_NUMBER = re.compile(
    r"\b(?=[IVXLCDM]{2})(M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3}))"
    r"(?:e|E|er|ER|ème)?\b"
)
# One letter is a number only before a word that calls for one: "Le" is not 50.
ROMAN_LETTER = re.compile(r"\b([IVX])(?:er|ER|e|E)(?=\s+(?:siècle|SI[EÈ]CLE|arr))")
ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
ORDINALS = {"premier": "1", "première": "1", "deuxième": "2", "second": "2", "seconde": "2"}

# Capitalized words that name nothing the facts should hold, once folded.
COMMON_CAPITALS = frozenset(
    """
    paris parisian parisians parisien parisienne parisiens france french francais francaise
    january february march april may june july august september october november december
    monday tuesday wednesday thursday friday saturday sunday
    street square avenue boulevard
    """.split()  # noqa: SIM905
)


@dataclass
class CheckResult:
    """The reasons to reject a story, and the names that only the verifier can judge."""

    failures: list[str] = field(default_factory=list)
    names_to_check: dict[int, list[str]] = field(default_factory=dict)


def check_story(
    output: WriterOutput, data: Mapping[str, object], language: Language
) -> CheckResult:
    place = cast(Mapping[str, str | None], data["place"])
    facts = {fact["id"]: fact for fact in cast(Sequence[Mapping[str, str]], data["facts"])}
    place_name = f"{place['name']} . {place['address'] or ''}"
    result = CheckResult()

    for index, sentence in enumerate(output.sentences):
        unknown = [identifier for identifier in sentence.fact_ids if identifier not in facts]
        if not sentence.fact_ids:
            result.failures.append(f"sentence {index}: cites no fact")
        elif unknown:
            result.failures.append(f"sentence {index}: unknown facts: {', '.join(unknown)}")
        else:
            cited = [facts[identifier] for identifier in sentence.fact_ids]
            _check_text(result, index, sentence.text, cited, place_name, language)
    _check_text(result, TEASER, output.teaser, list(facts.values()), place_name, language)

    if len(output.teaser) > config.MAXIMUM_TEASER_CHARACTERS:
        result.failures.append(
            f"teaser: {len(output.teaser)} characters, {config.MAXIMUM_TEASER_CHARACTERS} at most"
        )
    if fold(output.teaser) in {fold(sentence.text) for sentence in output.sentences}:
        result.failures.append("teaser: the same as a sentence of the body")
    words = sum(count_words(sentence.text) for sentence in output.sentences)
    if words not in config.BODY_WORDS:
        result.failures.append(
            f"body: {words} words, {config.BODY_WORDS.start} to {config.BODY_WORDS.stop - 1} "
            "expected"
        )
    breaks = [0, *output.paragraph_breaks, len(output.sentences)]
    if output.paragraph_breaks and any(first >= second for first, second in pairwise(breaks)):
        result.failures.append("paragraph_breaks: not ranks of sentences, in order")
    if len(output.themes) > config.MAXIMUM_THEMES:
        result.failures.append(f"themes: {len(output.themes)}, {config.MAXIMUM_THEMES} at most")
    if place["kind"] == "street" and (
        missing := missing_namesakes(str(place["name"]), [s.text for s in output.sentences])
    ):
        result.failures.append(
            "body: the street is named after several people, name each of them outside the "
            f"name of the street: {', '.join(missing)}"
        )
    return result


def missing_namesakes(street_name: str, sentences: Sequence[str]) -> list[str]:
    """The words of a street named after several people that the body gives only in that name."""
    # The conjunction only, in lowercase: "ET" in "Voie ET/20" is a code.
    if " et " not in f" {street_name} ":
        return []
    body = f" {fold(' '.join(sentences))} "
    # Each person must be named in the body itself, not only within the full name of the street.
    body = body.replace(f" {fold(street_name)} ", " ")
    _street_type, _, people = street_name.partition(" ")
    words = dict.fromkeys(match[0] for match in CAPITALIZED.finditer(people))
    return [word for word in words if f" {fold(word)} " not in body]


def _check_text(
    result: CheckResult,
    index: int,
    text: str,
    cited: Sequence[Mapping[str, str]],
    place_name: str,
    language: Language,
) -> None:
    label = "teaser" if index == TEASER else f"sentence {index}"
    if several_sentences(text):
        result.failures.append(f"{label}: more than one sentence")
    elif not SENTENCE_END.search(text):
        result.failures.append(f"{label}: does not end as a sentence")
    source = " . ".join(fact["text"] for fact in cited)
    dates = " ".join(fact["date"] for fact in cited if re.fullmatch(r"[\d-]+", fact["date"] or ""))

    known_numbers = numbers(f"{source} . {dates} . {place_name}")
    if missing := sorted(set(missing_numbers(text, known_numbers)), key=int):
        result.failures.append(f"{label}: numbers absent from its facts: {', '.join(missing)}")

    if unknown := unknown_names(text, f"{source} . {place_name}", language):
        if language == Language.ENGLISH:
            result.names_to_check[index] = unknown  # It can be the translation of a French name.
        else:
            result.failures.append(f"{label}: names absent from its facts: {', '.join(unknown)}")

    for quote in quotes(text):
        if not contains_words(f"{source} . {place_name}", quote):
            result.failures.append(f'{label}: not word for word in its facts: "{quote}"')

    for phrase in forbidden_phrases(language):
        if contains_words(text, phrase) and not contains_words(source, phrase):
            result.failures.append(f'{label}: forbidden unless a fact says it: "{phrase}"')


def several_sentences(text: str) -> bool:
    """Whether a sentence ends before the last one, outside quotes and their translations."""
    text = TRANSLATED_QUOTE.sub('""', QUOTE.sub('""', text))
    # Capitals ("P.C. DU") and initials ("J. Arnoux") end no sentence here.
    return any(
        word.casefold() not in ABBREVIATIONS and (word[-1].islower() or word.isdigit())
        for word in SENTENCE_BREAK.findall(text)
    )


def count_words(text: str) -> int:
    return sum(any(character.isalnum() for character in word) for word in text.split())


def contains_words(text: str, words: str) -> bool:
    return f" {fold(words)} " in f" {fold(text)} "


def quotes(text: str) -> Iterator[str]:
    """The quoted passages, in several parts when the quote is cut by an ellipsis."""
    for match in QUOTE.finditer(text):
        quote = next(group for group in match.groups() if group is not None)
        for part in re.split(r"\[?(?:…|\.{3})\]?", quote):
            if fold(part):
                yield part.strip()


def unknown_names(text: str, source: str, language: Language) -> list[str]:
    """The capitalized words of a text, outside quotes, that its sources do not hold."""
    without_quotes = QUOTE.sub(lambda match: " " * len(match[0]), text)
    if language == Language.ENGLISH:
        # The translation of a quote, between parentheses.
        without_quotes = re.sub(r"\([^)]*\)", lambda match: " " * len(match[0]), without_quotes)
    # A Roman numeral, "XVIIe siècle", is a number: the check of numbers judges it.
    for numeral in (ROMAN_NUMBER, ROMAN_LETTER):
        without_quotes = numeral.sub(lambda match: " " * len(match[0]), without_quotes)
    known = set(fold(source).split()) | COMMON_CAPITALS
    unknown = []
    for match in CAPITALIZED.finditer(without_quotes):
        if SENTENCE_START.search(without_quotes[: match.start()]):
            continue
        for word in fold(match[0]).split():
            # A plural or a feminine can differ from the source by its last letters.
            stem = word[: max(5, len(word) - 2)]
            if len(word) > 1 and word not in known and not _has_stem(known, word, stem):
                unknown.append(match[0])
                break
    return list(dict.fromkeys(unknown))


def _has_stem(known: set[str], word: str, stem: str) -> bool:
    return len(word) > 5 and any(other.startswith(stem) for other in known)


def numbers(text: str) -> set[str]:
    """Every number a text gives: digits, grouped digits, Roman numerals and ordinals."""
    found = {str(int(digits)) for digits in re.findall(r"\d+", text)}
    found |= {_join_digits(match[0]) for match in GROUPED_NUMBER.finditer(text)}
    found |= _roman_numbers(text)
    words = set(text.lower().split())
    return found | {number for word, number in ORDINALS.items() if word in words}


def missing_numbers(text: str, known: set[str]) -> Iterator[str]:
    rest = text
    for match in GROUPED_NUMBER.finditer(text):
        rest = rest.replace(match[0], " ", 1)
        # "1 200" is known as 1200, or as 1 and 200.
        parts = {str(int(digits)) for digits in re.findall(r"\d+", match[0])}
        if _join_digits(match[0]) not in known and not parts <= known:
            yield _join_digits(match[0])
    for digits in re.findall(r"\d+", rest):
        if str(int(digits)) not in known:
            yield str(int(digits))
    yield from _roman_numbers(rest) - known


def _join_digits(text: str) -> str:
    return str(int(re.sub(r"\D", "", text)))


def _roman_numbers(text: str) -> set[str]:
    numerals = [*ROMAN_NUMBER.findall(text), *ROMAN_LETTER.findall(text)]
    return {str(_roman_value(numeral)) for numeral in numerals if numeral}


def _roman_value(numeral: str) -> int:
    values = [ROMAN_VALUES[letter] for letter in numeral]
    following = [*values[1:], 0]
    return sum(
        -value if value < after else value for value, after in zip(values, following, strict=True)
    )
