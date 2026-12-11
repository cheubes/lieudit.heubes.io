"""The agent definitions and the skill, at the root of the repository."""

from pathlib import Path

import pytest
import yaml

from lieudit_pipeline import config
from lieudit_pipeline.llm.prompts import writer_instructions
from lieudit_pipeline.models import Language, Theme

CLAUDE_DIRECTORY = config.REPOSITORY_ROOT / ".claude"


def front_matter(path: Path) -> dict[str, object]:
    _, header, _ = path.read_text(encoding="utf-8").split("---\n", 2)
    content = yaml.safe_load(header)
    assert isinstance(content, dict)
    return content


@pytest.mark.parametrize(
    ("name", "model"),
    [("story-writer", config.WRITER_MODEL), ("story-verifier", config.VERIFIER_MODEL)],
)
def test_agents_have_the_recorded_model_and_two_tools(name: str, model: str) -> None:
    """AC-WRITE-18"""
    definition = front_matter(CLAUDE_DIRECTORY / "agents" / f"{name}.md")

    assert definition["name"] == name
    assert definition["model"] == model
    assert definition["tools"] == "Read, Write"


def test_only_the_maintainer_starts_the_skill() -> None:
    definition = front_matter(CLAUDE_DIRECTORY / "skills" / "write-stories" / "SKILL.md")

    assert definition["disable-model-invocation"] is True


@pytest.mark.parametrize("language", Language)
def test_instructions_hold_the_closed_list_of_themes(language: Language) -> None:
    [path] = writer_instructions(language)
    text = path.read_text(encoding="utf-8")

    assert ", ".join(Theme) in text
