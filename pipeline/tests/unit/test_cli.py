import runpy
import sys
from importlib.metadata import version

import pytest

from lieudit_pipeline.cli import COMMANDS, main


def test_help_lists_every_command(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])

    assert exit_info.value.code == 0
    output = capsys.readouterr().out
    assert all(command in output for command in COMMANDS)


def test_version_is_the_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])

    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"lieudit {version('lieudit-pipeline')}"


@pytest.mark.parametrize("arguments", [[], ["unknown"]])
def test_missing_or_unknown_command_is_a_usage_error(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(arguments)

    assert exit_info.value.code == 2
    assert "usage: lieudit" in capsys.readouterr().err


@pytest.mark.parametrize(
    "command", [name for name in COMMANDS if name not in ("fetch", "build", "write")]
)
def test_unimplemented_command_fails_with_one_line(
    command: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([command]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"lieudit {command}: not implemented yet\n"


def test_module_runs_the_command_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["lieudit", "stats"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("lieudit_pipeline", run_name="__main__")

    assert exit_info.value.code == 1
    assert capsys.readouterr().err == "lieudit stats: not implemented yet\n"
