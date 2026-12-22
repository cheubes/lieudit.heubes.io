from importlib.resources import as_file, files
from pathlib import Path

from lieudit_pipeline import config
from lieudit_pipeline.models import Language


def writer_instructions(language: Language, attempt: int = 1) -> list[Path]:
    """The instructions of a writer, with those of a second writing when there is one."""
    names = [config.WRITER_PROMPT] if attempt == 1 else [config.WRITER_PROMPT, config.RETRY_PROMPT]
    return [prompt_path(f"{name}.{language}.md") for name in names]


def verifier_instructions() -> list[Path]:
    return [prompt_path(f"{config.VERIFIER_PROMPT}.md")]


def memorial_verifier_instructions() -> list[Path]:
    return [prompt_path(f"{config.MEMORIAL_VERIFIER_PROMPT}.md")]


def forbidden_phrases(language: Language) -> list[str]:
    return prompt_path(f"forbidden-{language}.txt").read_text(encoding="utf-8").splitlines()


def prompt_path(name: str) -> Path:
    # The package is always installed from its folder: the file has a lasting path.
    with as_file(files("lieudit_pipeline").joinpath("prompts", name)) as path:
        return path
