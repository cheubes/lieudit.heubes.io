import re
import unicodedata


def normalize_spaces(text: object) -> str:
    """The text on one line, or an empty string when the source has none."""
    return re.sub(r"\s+", " ", str(text)).strip() if text is not None else ""


def fold(text: str) -> str:
    """Lowercase words without accents nor punctuation, to compare names and find terms."""
    # Before the conversion to ASCII, which would join the words around a curly apostrophe.
    words = re.sub(r"[^\w\u0300-\u036f]+", " ", text.replace("œ", "oe").replace("Œ", "Oe"))
    ascii_text = unicodedata.normalize("NFD", words).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()
