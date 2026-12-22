"""The files that the pipeline and the agents exchange, in data/work/runs/<run id>/."""

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from lieudit_pipeline.models import Language

WRITING = "w"
VERIFICATION = "v"
MEMORIAL_VERIFICATION = "m"

NAME = re.compile(r"(?P<stage>[wvm])(?P<attempt>\d)-(?P<language>fr|en)-(?P<number>\d+)")


@dataclass(frozen=True)
class Batch:
    """A batch that waits for its agent, or for the collection of what the agent wrote."""

    directory: Path
    name: str

    @property
    def input(self) -> Path:
        return self.directory / f"{self.name}.in.json"

    @property
    def output(self) -> Path:
        return self.directory / f"{self.name}.out.json"

    @property
    def stage(self) -> str:
        return self._parts["stage"]

    @property
    def attempt(self) -> int:
        return int(self._parts["attempt"])

    @property
    def language(self) -> Language:
        return Language(self._parts["language"])

    @property
    def _parts(self) -> re.Match[str]:
        match = NAME.fullmatch(self.name)
        if match is None:
            raise ValueError(f"not the name of a batch: {self.name}")
        return match

    def read_items(self) -> dict[str, Mapping[str, object]]:
        items = json.loads(self.input.read_text(encoding="utf-8"))
        return {item["key"]: item for item in items}

    def read_output(self) -> dict[str, object] | None:
        """The objects written by the agent, by key, or nothing when the file is unreadable."""
        try:
            rows = json.loads(self.output.read_text(encoding="utf-8"))
        except ValueError:
            return None
        if not isinstance(rows, list):
            return None
        return {str(row["key"]): row for row in rows if isinstance(row, dict) and "key" in row}

    def archive(self) -> None:
        """Put both files away: what they held is in the work database."""
        done = self.directory / "done"
        done.mkdir(exist_ok=True)
        self.output.replace(done / self.output.name)
        self.input.replace(done / self.input.name)

    def set_aside_output(self) -> None:
        """Keep an unreadable file for inspection, and leave the batch to a new agent."""
        unreadable = self.directory / "unreadable"
        unreadable.mkdir(exist_ok=True)
        number = len(list(unreadable.glob(f"{self.name}.*"))) + 1
        self.output.replace(unreadable / f"{self.name}.{number}.out.json")


def pending_batches(directory: Path) -> list[Batch]:
    names = (path.name.removesuffix(".in.json") for path in directory.glob("*.in.json"))
    return [Batch(directory, name) for name in sorted(names, key=_order)]


def write_batches(
    directory: Path,
    stage: str,
    attempt: int,
    language: Language,
    items: Sequence[Mapping[str, object]],
    size: int,
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    prefix = f"{stage}{attempt}-{language}-"
    used = [
        int(path.name.removeprefix(prefix).split(".")[0])
        for path in directory.rglob(f"{prefix}*.in.json")
    ]
    first = max(used, default=0) + 1
    for number, chunk in enumerate(chunks(items, size), start=first):
        path = Batch(directory, f"{prefix}{number}").input
        # Written aside first: a half-written input would be given to an agent.
        partial = path.with_suffix(".partial")
        partial.write_text(json.dumps(chunk, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        partial.replace(path)


def chunks(
    items: Sequence[Mapping[str, object]], size: int
) -> Iterable[Sequence[Mapping[str, object]]]:
    return (items[start : start + size] for start in range(0, len(items), size))


def _order(name: str) -> tuple[str, int]:
    prefix, number = name.rsplit("-", 1)
    return prefix, int(number)
