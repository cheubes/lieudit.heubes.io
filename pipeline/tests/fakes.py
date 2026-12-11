import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import parse_qs

import httpx2

from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.merimee import MERIMEE
from lieudit_pipeline.sources.opendatasoft import OpendatasoftAdapter
from lieudit_pipeline.sources.wikidata import ENDPOINT, QUERIES

SOURCES = Path(__file__).parent / "fixtures" / "sources"

Answer = Callable[[httpx2.Request], httpx2.Response]


class FakeWeb:
    """Serves the synthetic extracts at the address of each source."""

    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []
        self.answers: dict[str, Answer] = {
            MERIMEE.url: answer_with("merimee.csv"),
            ENDPOINT: self.answer_query,
        }
        for adapter in ADAPTERS.values():
            if isinstance(adapter, OpendatasoftAdapter):
                self.answers[adapter.url] = answer_with(f"{adapter.dataset}.{adapter.format}")

    def client(self) -> httpx2.Client:
        return httpx2.Client(transport=httpx2.MockTransport(self.handle))

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.answers[str(request.url)](request)

    @staticmethod
    def answer_query(request: httpx2.Request) -> httpx2.Response:
        return serve(f"wikidata/{query_name(request)}.json")


def query_name(request: httpx2.Request) -> str:
    query = parse_qs(request.content.decode())["query"][0]
    return next((name for name, text in QUERIES.items() if text == query), "labels")


def labelled_values(request: httpx2.Request) -> list[str]:
    return re.findall(r"wd:(Q\d+)", parse_qs(request.content.decode())["query"][0])


def answer_with(name: str) -> Answer:
    return lambda _: serve(name)


def serve(name: str) -> httpx2.Response:
    return httpx2.Response(200, content=(SOURCES / name).read_bytes())
