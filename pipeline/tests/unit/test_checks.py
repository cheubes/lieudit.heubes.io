import pytest

from lieudit_pipeline.llm.checks import CheckResult, check_story, numbers, quotes
from lieudit_pipeline.llm.writer import WriterOutput
from lieudit_pipeline.models import Language, Sentence, Theme

FACTS = [
    {"id": "f1", "kind": "inscription", "date": None, "text": "ICI VÉCUT / ZÉLIE MARTIN / EN 1901"},
    {"id": "f2", "kind": "history", "date": None, "text": "Bâtie au XVIIIe siècle, 1 200 pas."},
    {"id": "f3", "kind": "event", "date": "1907-06-24", "text": "Dénomination par arrêté"},
    {"id": "f4", "kind": "author", "date": None, "text": "Architecte : Anselme Dupont"},
    {"id": "f5", "kind": "history", "date": None, "text": "La plus haute, dit le Tribunal."},
]
DATA = {
    "place": {
        "id": "p",
        "kind": "plaque",
        "name": "Maison de l'Œillet",
        "district": "5e arrondissement",
        "address": "3 RUE IMAGINAIRE",
    },
    "facts": FACTS,
}
FILLER = "une maison " * 19 + "une maison."


def check(
    text: str = "Une maison.",
    *facts: str,
    language: Language = Language.FRENCH,
    teaser: str = "Une horloge, une rue.",
    filler: str = FILLER,
    breaks: tuple[int, ...] = (),
    themes: tuple[Theme, ...] = (),
) -> CheckResult:
    """Checks a story whose first sentence is the text, then enough words to be long enough."""
    output = WriterOutput(
        key="p--fr",
        teaser=teaser,
        sentences=(
            Sentence(text=text, fact_ids=facts or ("f1",)),
            Sentence(text=filler, fact_ids=("f1",)),
        ),
        paragraph_breaks=breaks,
        themes=themes,
    )
    return check_story(output, DATA, language)


def check_street(name: str, text: str) -> list[str]:
    output = WriterOutput(
        key="s--fr",
        teaser="Une horloge, une rue.",
        sentences=(Sentence(text=text, fact_ids=("f1",)), Sentence(text=FILLER, fact_ids=("f1",))),
        paragraph_breaks=(),
        themes=(),
    )
    place = {
        "id": "s",
        "kind": "street",
        "name": name,
        "district": "5e arrondissement",
        "address": name,
    }
    return check_story(output, {**DATA, "place": place}, Language.FRENCH).failures


@pytest.mark.parametrize(
    ("text", "missing"),
    [
        ("La place porte le nom de Maurice.", "Josette, Audin"),
        ("Elle a été dénommée place Josette et Maurice Audin.", "Josette, Maurice, Audin"),
        ("Le nom de Maurice Audin a été donné à la place Josette et Maurice Audin.", "Josette"),
    ],
)
def test_street_named_after_several_people_names_each_of_them(text: str, missing: str) -> None:
    """AC-WRITE-19"""
    assert check_street("Place Josette et Maurice Audin", text) == [
        "body: the street is named after several people, name each of them outside the name "
        f"of the street: {missing}"
    ]


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("Place Josette et Maurice Audin", "Elle porte le nom de Josette et Maurice Audin."),
        ("Rue Pierre et Marie Curie", "Elle honore Marie Curie et Pierre Curie."),
        ("Rue de l'Estrapade", "Elle conduisait à l'estrapade."),
    ],
)
def test_street_whose_namesakes_are_all_named_passes(name: str, text: str) -> None:
    assert check_street(name, text) == []


@pytest.mark.parametrize("name", ["Voie ET/20", "Rue de Sambre-Et-Meuse"])
def test_street_without_the_conjunction_et_has_no_namesakes_to_name(name: str) -> None:
    """AC-WRITE-19"""
    assert check_street(name, "Elle relie deux avenues.") == []


def test_only_streets_must_name_each_namesake() -> None:
    plaque = {
        "id": "p",
        "kind": "plaque",
        "name": "Edmond Grasset et Marcel Bonnet",
        "address": None,
    }
    output = WriterOutput(
        key="p--fr",
        teaser="Une horloge, une rue.",
        sentences=(Sentence(text=FILLER, fact_ids=("f1",)),),
        paragraph_breaks=(),
        themes=(),
    )
    assert check_story(output, {**DATA, "place": plaque}, Language.FRENCH) == CheckResult()


def test_sound_story_passes() -> None:
    assert check("Zélie Martin vécut ici en 1901.") == CheckResult()


def test_sentence_must_cite_facts_of_its_place() -> None:
    """AC-WRITE-05"""
    assert check("Une maison.", "f1", "other/f9").failures == [
        "sentence 0: unknown facts: other/f9"
    ]

    output = WriterOutput(
        key="p--fr",
        teaser="Une rue.",
        sentences=(Sentence(text=FILLER * 2, fact_ids=()),),
        paragraph_breaks=(),
        themes=(),
    )
    assert check_story(output, DATA, Language.FRENCH).failures == ["sentence 0: cites no fact"]


@pytest.mark.parametrize(
    ("text", "fact", "missing"),
    [
        ("Elle y vécut en 1902.", "f1", "1902"),
        ("Elle y vécut en 1901.", "f2", "1901"),
        ("Bâtie au XVIIe siècle.", "f2", "17"),
        ("Bâtie au Ve siècle.", "f2", "5"),
        ("Longue de 1 300 pas.", "f2", "1300"),
        ("Nommée en 1908.", "f3", "1908"),
        ("Le roi Louis XIV y passa.", "f2", "14"),
    ],
)
def test_number_absent_from_the_cited_facts_is_rejected(text: str, fact: str, missing: str) -> None:
    """AC-WRITE-06"""
    failures = check(text, fact).failures
    assert f"sentence 0: numbers absent from its facts: {missing}" in failures


@pytest.mark.parametrize(
    ("text", "fact"),
    [
        ("Elle y vécut en 1901.", "f1"),
        ("Bâtie au 18e siècle.", "f2"),
        ("Longue de 1200 pas.", "f2"),
        ("Longue de 1\N{NO-BREAK SPACE}200 pas.", "f2"),
        ("Nommée le 24 juin 1907.", "f3"),
        ("Au 3 rue Imaginaire, une maison.", "f2"),
        ("Le nom de la rue, ce jardin, et Ce mur.", "f2"),
    ],
)
def test_number_of_the_cited_facts_is_accepted(text: str, fact: str) -> None:
    """AC-WRITE-06"""
    assert not [failure for failure in check(text, fact).failures if "numbers" in failure]


def test_a_century_in_roman_numerals_is_not_taken_for_a_name() -> None:
    """AC-WRITE-06: Mérimée writes "18e siècle", the French stories "XVIIIe siècle"."""
    facts = [
        {
            "id": "f1",
            "kind": "history",
            "date": None,
            "text": "Campagne : 18e siècle ; 1er quart 19e siècle",
        }
    ]
    output = WriterOutput(
        key="p--fr",
        teaser="Une maison du XVIIIe siècle.",
        sentences=(
            Sentence(
                text="Bâtie au XVIIIe siècle, reprise au premier quart du XIXe siècle.",
                fact_ids=("f1",),
            ),
            Sentence(text=FILLER, fact_ids=("f1",)),
        ),
        paragraph_breaks=(),
        themes=(),
    )

    result = check_story(output, DATA | {"facts": facts}, Language.FRENCH)

    assert result.failures == []
    assert result.names_to_check == {}


def test_reads_numbers_in_all_their_forms() -> None:
    assert numbers("XVIIIe, XIIIE SIÈCLE, Ier siècle, MDCLXXIII, premier, 1 200, 007") == {
        *("18", "13", "1", "1673", "1200", "200", "7"),
    }
    assert numbers("IIII, MIXTE, Le, Ce, D'un") == set()


@pytest.mark.parametrize(
    ("teaser", "accepted"), [("x" * 139 + ".", True), ("x" * 140 + ".", False)], ids=["140", "141"]
)
def test_teaser_length(teaser: str, accepted: bool) -> None:
    """AC-WRITE-07"""
    expected = [] if accepted else ["teaser: 141 characters, 140 at most"]
    assert check(teaser=teaser).failures == expected


@pytest.mark.parametrize(
    ("words", "accepted"), [(39, False), (40, True), (160, True), (161, False)]
)
def test_body_length(words: int, accepted: bool) -> None:
    """AC-WRITE-07"""
    expected = [] if accepted else [f"body: {words} words, 40 to 160 expected"]
    assert check("Une maison.", filler="mot " * (words - 3) + "mot.").failures == expected


def test_punctuation_is_not_a_word() -> None:
    assert check("Une maison : oui !", filler="mot " * 36 + "mot.").failures == []


@pytest.mark.parametrize(
    ("text", "fact", "unknown"),
    [
        ("Elle connut Gustave Eiffel.", "f1", "Gustave, Eiffel"),
        ("La maison d'Eiffel.", "f1", "Eiffel"),
        ("L'Opéra est loin.", "f1", "Opéra"),
        ("Bâtie par Anselme Dupont.", "f1", "Anselme, Dupont"),
    ],
)
def test_french_story_names_only_what_its_facts_name(text: str, fact: str, unknown: str) -> None:
    result = check(text, fact)
    assert result.failures == [f"sentence 0: names absent from its facts: {unknown}"]


@pytest.mark.parametrize(
    "text",
    [
        "Bâtie par Anselme Dupont.",
        "La maison de l'Œillet, rue Imaginaire, à Paris.",
        "Le Tribunaux parisien.",
    ],
)
def test_known_names_are_accepted(text: str) -> None:
    assert check(text, "f4", "f5").failures == []


def test_first_word_of_a_sentence_is_not_a_name() -> None:
    assert check("Une maison. Ailleurs, rien.", "f4", "f5").failures == [
        "sentence 0: more than one sentence"
    ]


def test_unknown_name_of_an_english_story_goes_to_the_verifier() -> None:
    result = check(
        "The Architect (Master Builder) was Anselme Dupont's friend.",
        "f4",
        language=Language.ENGLISH,
        teaser="A Mysterious house.",
    )
    assert result.failures == []
    assert result.names_to_check == {-1: ["Mysterious"]}


def test_quotes_are_word_for_word() -> None:
    assert check('La plaque dit "ICI VÉCUT ZÉLIE MARTIN".').failures == []
    assert check('La plaque dit "Ici vécut … en 1901".').failures == []
    assert check('La plaque dit "ICI MOURUT ZÉLIE MARTIN".').failures == [
        'sentence 0: not word for word in its facts: "ICI MOURUT ZÉLIE MARTIN"'
    ]
    assert list(quotes('« un », “deux”, "trois [...] quatre"')) == ["un", "deux", "trois", "quatre"]


def test_straight_and_curly_apostrophes_are_the_same() -> None:
    facts = [
        {"id": "f1", "kind": "history", "date": None, "text": "Aujourd\u2019hui, l\u2019Hospice."}
    ]
    for quote in ("Aujourd'hui, l'Hospice", "Aujourd\u2019hui, l\u2019Hospice"):
        output = WriterOutput(
            key="p--fr",
            teaser="Une rue.",
            sentences=(
                Sentence(text=f'Une rue, l\'Hospice, "{quote}". {FILLER}', fact_ids=("f1",)),
            ),
            paragraph_breaks=(),
            themes=(),
        )
        assert check_story(output, DATA | {"facts": facts}, Language.FRENCH) == CheckResult()


def test_forbidden_phrase_needs_a_fact() -> None:
    assert check("La maison la plus haute.", "f5").failures == []
    assert check("La maison la plus haute.", "f2").failures == [
        'sentence 0: forbidden unless a fact says it: "la plus"'
    ]
    assert check("Une maison uniquement.", "f2").failures == []


def test_teaser_is_checked_against_every_fact() -> None:
    assert check(teaser="Anselme Dupont, 1901.").failures == []
    assert check(teaser="Gustave Eiffel, 1902.").failures == [
        "teaser: numbers absent from its facts: 1902",
        "teaser: names absent from its facts: Eiffel",
    ]
    assert check("Une maison.", teaser="Une maison !").failures == [
        "teaser: the same as a sentence of the body"
    ]


@pytest.mark.parametrize("breaks", [(0,), (2,), (1, 1)])
def test_paragraphs_start_at_a_sentence(breaks: tuple[int, ...]) -> None:
    assert check(breaks=(1,)).failures == []
    assert check(breaks=breaks).failures == ["paragraph_breaks: not ranks of sentences, in order"]


def test_three_themes_at_most() -> None:
    assert check(themes=tuple(Theme)[:3]).failures == []
    assert check(themes=tuple(Theme)[:4]).failures == ["themes: 4, 3 at most"]


@pytest.mark.parametrize(
    ("text", "teaser", "failure"),
    [
        ("Une maison. Une horloge.", "Une horloge, une rue.", "sentence 0: more than one sentence"),
        ("Une maison", "Une horloge, une rue.", "sentence 0: does not end as a sentence"),
        ("Une maison.", "En 1901, une horlogère. Ici, rien.", "teaser: more than one sentence"),
        ("Une maison.", "Une horloge, une rue", "teaser: does not end as a sentence"),
    ],
)
def test_teaser_and_sentences_are_one_sentence(text: str, teaser: str, failure: str) -> None:
    """AC-WRITE-20"""
    assert check(text, teaser=teaser).failures == [failure]


@pytest.mark.parametrize(
    "text",
    [
        "A house at no. 3 Rue Imaginaire.",
        "Built by J. Martin.",
        "A plaque of the P.C. DU COLONEL MARTIN.",
        'It reads "ICI VÉCUT. ZÉLIE MARTIN".',
        'It reads "ICI VÉCUT ZÉLIE MARTIN."',
        'It reads "ICI VÉCUT ZÉLIE MARTIN" (Zélie Martin lived here. We remember her).',
        "Who lived here?",
    ],
)
def test_abbreviations_initials_capitals_and_quotes_end_no_sentence(text: str) -> None:
    """AC-WRITE-20"""
    assert check(text, language=Language.ENGLISH).failures == []
