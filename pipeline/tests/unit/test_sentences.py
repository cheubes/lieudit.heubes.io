"""AC-PIPE-06: one sentence of a free text is one fact."""

import pytest

from lieudit_pipeline.build.sentences import split_sentences


@pytest.mark.parametrize(
    ("text", "sentences"),
    [
        ("Bâti en 1650. Vendu en 1700.", ["Bâti en 1650.", "Vendu en 1700."]),
        ("Pourquoi ? On l'ignore !", ["Pourquoi ?", "On l'ignore !"]),
        (
            "Ouverte vers 1200. 12 maisons y restent.",
            ["Ouverte vers 1200.", "12 maisons y restent."],
        ),
        ('Une enseigne. "Au Coq" la nommait.', ["Une enseigne.", '"Au Coq" la nommait.']),
        ("Deux  lignes\nsans point", ["Deux lignes sans point"]),
        ("Percée au no 3. elle fut prolongée.", ["Percée au no 3. elle fut prolongée."]),
        ("", []),
        (None, []),
    ],
)
def test_splits_after_final_punctuation(text: str | None, sentences: list[str]) -> None:
    """AC-PIPE-06"""
    assert split_sentences(text) == sentences


@pytest.mark.parametrize(
    "text",
    [
        "Fondé vers 52 av. J.-C. Il reste un mur",
        "Près de St. Médard",
        "Vendu à M. Dupont et à Mme. Durand",
        "Dessiné par C. A. Questel",
        "Nommé par arr. mun. du 3 mai",
        "Nommé par déc. Mun. Du 22 octobre",
        "Voir (cf. Sauval, vol. II)",
    ],
)
def test_keeps_abbreviations_and_initials_whole(text: str) -> None:
    """AC-PIPE-06"""
    assert split_sentences(text) == [text]
