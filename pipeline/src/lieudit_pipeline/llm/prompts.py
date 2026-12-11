from importlib.resources import as_file, files
from pathlib import Path

from lieudit_pipeline import config
from lieudit_pipeline.models import Language


def writer_instructions(language: Language) -> Path:
    return _prompt_path(f"{config.WRITER_PROMPT}.{language}.md")


def _prompt_path(name: str) -> Path:
    # The package is always installed from its folder: the file has a lasting path.
    with as_file(files("lieudit_pipeline").joinpath("prompts", name)) as path:
        return path
