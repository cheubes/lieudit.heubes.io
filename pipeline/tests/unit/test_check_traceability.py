from pathlib import Path

import pytest
from check_traceability import (
    Step,
    find_problems,
    main,
    parse_criteria,
    parse_steps,
    python_citations,
    typescript_citations,
)

SPECIFICATIONS = """\
- **AC-DEMO-01** [test] Given a thing, then it works.
- **AC-DEMO-02** [manual] Looked at by hand, unlike AC-DEMO-01.
- **AC-DEMO-03** [retired] Retired by ADR-0001.
"""

PLAN = """\
## [x] 1. First

Delivers: AC-DEMO-01.

## [ ] 2. Second

Delivers: AC-DEMO-02.

## [ ] 3. Third

Delivers: none.
"""

CITED = {"AC-DEMO-01": {"pipeline/tests/unit/test_demo.py"}}


def test_parses_criteria_with_their_tag() -> None:
    assert parse_criteria(SPECIFICATIONS) == [
        ("AC-DEMO-01", "test"),
        ("AC-DEMO-02", "manual"),
        ("AC-DEMO-03", "retired"),
    ]


def test_parses_steps_with_their_checkbox_and_deliveries() -> None:
    assert parse_steps(PLAN) == [
        Step(1, True, ("AC-DEMO-01",)),
        Step(2, False, ("AC-DEMO-02",)),
        Step(3, False, ()),
    ]


def test_python_citations_come_from_docstrings_only() -> None:
    source = '''
"""Module: AC-DEMO-01."""

TEXT = "AC-DEMO-99"


class TestDemo:
    """AC-DEMO-02"""

    def test_demo(self) -> None:
        """AC-DEMO-03, AC-DEMO-04"""
'''
    assert python_citations(source) == {"AC-DEMO-01", "AC-DEMO-02", "AC-DEMO-03", "AC-DEMO-04"}


def test_typescript_citations_come_from_the_start_of_titles_only() -> None:
    source = """
test('AC-DEMO-01: lists the places', () => {});
test.skip("AC-DEMO-02, AC-DEMO-03: both", () => {});
test('explains AC-DEMO-98 later', () => {});
const text = 'AC-DEMO-99: not a test';
"""
    assert typescript_citations(source) == {"AC-DEMO-01", "AC-DEMO-02", "AC-DEMO-03"}


def test_consistent_documents_have_no_problem() -> None:
    assert find_problems(parse_criteria(SPECIFICATIONS), parse_steps(PLAN), CITED) == []


@pytest.mark.parametrize(
    ("criteria", "steps", "citations", "problem"),
    [
        (
            [("AC-DEMO-01", "test"), ("AC-DEMO-01", "test")],
            [Step(1, False, ("AC-DEMO-01",))],
            {},
            "AC-DEMO-01: defined 2 times",
        ),
        (
            [("AC-DEMO-01", "tset")],
            [Step(1, False, ("AC-DEMO-01",))],
            {},
            "AC-DEMO-01: unknown tag [tset]",
        ),
        ([("AC-DEMO-01", "test")], [Step(1, False, ())], {}, "AC-DEMO-01: delivered by no step"),
        (
            [("AC-DEMO-01", "test")],
            [Step(1, False, ("AC-DEMO-01",)), Step(2, False, ("AC-DEMO-01",))],
            {},
            "AC-DEMO-01: delivered by several steps: 1, 2",
        ),
        (
            [],
            [Step(1, False, ("AC-DEMO-09",))],
            {},
            "AC-DEMO-09: delivered by step 1 but not defined",
        ),
        (
            [("AC-DEMO-01", "e2e")],
            [Step(1, True, ("AC-DEMO-01",))],
            {},
            "AC-DEMO-01: step 1 is checked but no test cites it",
        ),
        (
            [],
            [],
            {"AC-DEMO-09": {"b.py", "a.py"}},
            "AC-DEMO-09: cited by a.py, b.py but not defined",
        ),
        (
            [("AC-DEMO-01", "retired")],
            [Step(1, False, ("AC-DEMO-01",))],
            {},
            "AC-DEMO-01: retired but delivered by step 1",
        ),
        (
            [("AC-DEMO-01", "retired")],
            [],
            {"AC-DEMO-01": {"a.py"}},
            "AC-DEMO-01: retired but cited by a.py",
        ),
    ],
)
def test_reports_each_kind_of_problem(
    criteria: list[tuple[str, str]],
    steps: list[Step],
    citations: dict[str, set[str]],
    problem: str,
) -> None:
    assert find_problems(criteria, steps, citations) == [problem]


def test_manual_criterion_of_a_checked_step_needs_no_test() -> None:
    steps = [Step(1, True, ("AC-DEMO-02",))]
    assert find_problems([("AC-DEMO-02", "manual")], steps, {}) == []


def write_repository(root: Path, specifications: str, plan: str) -> None:
    files = {
        "specs/functional-specifications.md": specifications,
        "specs/implementation-plan.md": plan,
        "pipeline/tests/unit/test_demo.py": '"""AC-DEMO-01"""\n',
        "site/src/lib/demo.test.ts": "test('AC-DEMO-02: demo', () => {});\n",
        "site/e2e/demo.e2e.ts": "test('AC-DEMO-01: demo', () => {});\n",
    }
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(content, encoding="utf-8")


def test_main_reads_the_repository(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_repository(tmp_path, SPECIFICATIONS, PLAN)

    assert main(tmp_path) == 0
    assert capsys.readouterr().out == (
        "3 criteria, 1 of 3 steps checked, 2 criteria cited by tests, 0 problems\n"
    )


def test_main_fails_on_a_problem(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_repository(tmp_path, SPECIFICATIONS, PLAN.replace("AC-DEMO-02", "none"))

    assert main(tmp_path) == 1
    assert capsys.readouterr().err == "AC-DEMO-02: delivered by no step\n"


def test_main_fails_when_nothing_can_be_parsed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_repository(tmp_path, "No criterion.", PLAN)

    assert main(tmp_path) == 1
    assert "has the format changed?" in capsys.readouterr().err
