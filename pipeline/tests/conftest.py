import socket
from collections.abc import Iterator

import httpx2
import pytest

from lieudit_pipeline.fetch import create_client


@pytest.fixture(autouse=True)
def forbid_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only live tests may reach the network."""
    if request.node.get_closest_marker("live"):
        return

    def refuse(*_: object) -> None:
        raise AssertionError("a test without the live marker reached the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture(scope="session")
def live_client() -> Iterator[httpx2.Client]:
    with create_client() as client:
        try:
            client.head("https://www.data.gouv.fr/")
        except httpx2.TransportError as error:
            pytest.skip(f"network unavailable: {error}")
        yield client
