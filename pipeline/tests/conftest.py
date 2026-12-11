import socket
from collections.abc import Iterator
from pathlib import Path

import httpx2
import pytest

from lieudit_pipeline import config
from lieudit_pipeline.fetch import create_client


@pytest.fixture(autouse=True)
def forbid_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only live tests may reach the network."""
    if request.node.get_closest_marker("live"):
        return

    def refuse(*_: object) -> None:
        raise AssertionError("a test without the live marker reached the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture(autouse=True)
def use_temporary_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No test reads or writes the data directory of the repository."""
    monkeypatch.setattr(config, "RAW_DIRECTORY", tmp_path / "raw")
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "work" / "lieudit.duckdb")
    monkeypatch.setattr(config, "EXCLUSIONS_PATH", tmp_path / "published" / "exclusions.yml")


@pytest.fixture(scope="session")
def live_client() -> Iterator[httpx2.Client]:
    with create_client() as client:
        try:
            client.head("https://www.data.gouv.fr/")
        except httpx2.TransportError as error:
            pytest.skip(f"network unavailable: {error}")
        yield client
