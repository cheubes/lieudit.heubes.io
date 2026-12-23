import subprocess
import sys
from pathlib import Path

import pytest

from lieudit_pipeline import config
from lieudit_pipeline.cli import main
from lieudit_pipeline.db import open_database

HOLD_THE_DATABASE = """
import sys, time, duckdb
connection = duckdb.connect(sys.argv[1])
print("held", flush=True)
time.sleep(float(sys.argv[2]))
connection.close()
"""


def hold_database(path: Path, seconds: float) -> subprocess.Popen[str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        [sys.executable, "-c", HOLD_THE_DATABASE, str(path), str(seconds)],
        stdout=subprocess.PIPE,
        text=True,
    )
    assert process.stdout is not None
    assert process.stdout.readline() == "held\n"
    return process


def test_a_command_waits_while_another_holds_the_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-PIPE-25"""
    monkeypatch.setattr(config, "DATABASE_LOCK_POLL_SECONDS", 0.1)
    process = hold_database(config.DATABASE_PATH, 1.0)

    with open_database(config.DATABASE_PATH) as connection:
        assert connection.execute("SELECT count(*) FROM runs").fetchone() == (0,)
    assert process.wait() == 0


def test_a_command_fails_when_the_database_stays_held(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-PIPE-25"""
    monkeypatch.setattr(config, "DATABASE_LOCK_WAIT_SECONDS", 0.3)
    monkeypatch.setattr(config, "DATABASE_LOCK_POLL_SECONDS", 0.1)
    process = hold_database(config.DATABASE_PATH, 5.0)

    try:
        assert main(["stats"]) == 1
    finally:
        process.kill()
        process.wait()

    assert capsys.readouterr().err == "lieudit stats: lieudit.duckdb is held by another command\n"
