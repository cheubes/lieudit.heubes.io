"""Check that the acceptance criteria, the plan steps and the tests agree.

The rules are in "Tests" in specs/technical-specifications.md. Standard library only, and
compatible with the Python of macOS (3.9), so that it runs without the pipeline.
"""

import ast
import re
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

TAGS = {"test", "e2e", "live", "manual", "retired"}
AUTOMATED_TAGS = {"test", "e2e", "live"}

CRITERION_ID = re.compile(r"\bAC-[A-Z]+-\d+\b")
CRITERION = re.compile(r"^- \*\*(AC-[A-Z]+-\d+)\*\* \[([a-z0-9]+)\]", re.MULTILINE)
STEP = re.compile(r"^## \[([ x])\] (\d+)\. ", re.MULTILINE)
DELIVERS = re.compile(r"^Delivers: (.*)$", re.MULTILINE)
TEST_TITLE = re.compile(r"""\b(?:test|it|describe)(?:\.\w+)*\(\s*(['"`])(.*?)\1""", re.DOTALL)
TITLE_CITATIONS = re.compile(r"^AC-[A-Z]+-\d+(?:, AC-[A-Z]+-\d+)*(?=:)")


@dataclass(frozen=True)
class Step:
    number: int
    checked: bool
    delivers: tuple[str, ...]


def parse_criteria(specifications: str) -> list[tuple[str, str]]:
    return [(match[1], match[2]) for match in CRITERION.finditer(specifications)]


def parse_steps(plan: str) -> list[Step]:
    headings = list(STEP.finditer(plan))
    steps = []
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(plan)
        delivers = DELIVERS.search(plan, heading.end(), end)
        identifiers = CRITERION_ID.findall(delivers[1]) if delivers else []
        steps.append(Step(int(heading[2]), heading[1] == "x", tuple(identifiers)))
    return steps


def python_citations(source: str) -> set[str]:
    documented = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    docstrings = (
        ast.get_docstring(node) or ""
        for node in ast.walk(ast.parse(source))
        if isinstance(node, documented)
    )
    return {identifier for text in docstrings for identifier in CRITERION_ID.findall(text)}


def typescript_citations(source: str) -> set[str]:
    cited = (TITLE_CITATIONS.match(title[2]) for title in TEST_TITLE.finditer(source))
    return {identifier for match in cited if match for identifier in CRITERION_ID.findall(match[0])}


def collect_citations(root: Path) -> dict[str, set[str]]:
    """Map each cited criterion to the files that cite it."""
    files = [
        *((path, python_citations) for path in root.glob("pipeline/tests/**/*.py")),
        *((path, typescript_citations) for path in root.glob("site/src/**/*.test.ts")),
        *((path, typescript_citations) for path in root.glob("site/e2e/**/*.e2e.ts")),
    ]
    citations: dict[str, set[str]] = {}
    for path, extract in files:
        for identifier in extract(path.read_text(encoding="utf-8")):
            citations.setdefault(identifier, set()).add(str(path.relative_to(root)))
    return citations


def find_problems(
    criteria: Iterable[tuple[str, str]], steps: Iterable[Step], citations: dict[str, set[str]]
) -> list[str]:
    criteria, steps = list(criteria), list(steps)
    problems = [
        f"{identifier}: defined {count} times"
        for identifier, count in Counter(identifier for identifier, _ in criteria).items()
        if count > 1
    ]
    tags = dict(criteria)
    delivered_by: dict[str, list[int]] = {identifier: [] for identifier in tags}
    for step in steps:
        for identifier in step.delivers:
            if identifier in tags:
                delivered_by[identifier].append(step.number)
            else:
                problems.append(f"{identifier}: delivered by step {step.number} but not defined")

    checked_steps = {step.number for step in steps if step.checked}
    for identifier, tag in tags.items():
        numbers = delivered_by[identifier]
        listed = ", ".join(map(str, numbers))
        if tag not in TAGS:
            problems.append(f"{identifier}: unknown tag [{tag}]")
        elif tag == "retired":
            if numbers:
                problems.append(f"{identifier}: retired but delivered by step {listed}")
            if identifier in citations:
                files = ", ".join(sorted(citations[identifier]))
                problems.append(f"{identifier}: retired but cited by {files}")
        elif not numbers:
            problems.append(f"{identifier}: delivered by no step")
        elif len(numbers) > 1:
            problems.append(f"{identifier}: delivered by several steps: {listed}")
        elif tag in AUTOMATED_TAGS and numbers[0] in checked_steps and identifier not in citations:
            problems.append(f"{identifier}: step {listed} is checked but no test cites it")

    for identifier in sorted(citations.keys() - tags.keys()):
        files = ", ".join(sorted(citations[identifier]))
        problems.append(f"{identifier}: cited by {files} but not defined")
    return problems


def main(root: Path) -> int:
    specifications = (root / "specs/functional-specifications.md").read_text(encoding="utf-8")
    plan = (root / "specs/implementation-plan.md").read_text(encoding="utf-8")
    criteria, steps = parse_criteria(specifications), parse_steps(plan)
    if not criteria or not steps:
        print("No criterion or no step found: has the format changed?", file=sys.stderr)
        return 1

    citations = collect_citations(root)
    problems = find_problems(criteria, steps, citations)
    for problem in problems:
        print(problem, file=sys.stderr)
    checked = sum(step.checked for step in steps)
    print(
        f"{len(criteria)} criteria, {checked} of {len(steps)} steps checked, "
        f"{len(citations)} criteria cited by tests, {len(problems)} problems"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(__file__).resolve().parent.parent))
