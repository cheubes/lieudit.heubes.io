import re
import unicodedata


def normalize_spaces(text: object) -> str:
    """The text on one line, or an empty string when the source has none."""
    return re.sub(r"\s+", " ", str(text)).strip() if text is not None else ""


def fold(text: str) -> str:
    """Lowercase words without accents nor punctuation, to compare names and find terms."""
    ascii_text = (
        unicodedata.normalize("NFD", text.replace("œ", "oe").replace("Œ", "Oe"))
        .encode("ascii", "ignore")
        .decode()
    )
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()
