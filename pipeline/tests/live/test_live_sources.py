"""AC-LIVE-01: the sources still answer, with the fields that the adapters read."""

import json
from itertools import islice
from pathlib import Path

import httpx2
import pytest

from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.merimee import FILE_NAME, MERIMEE
from lieudit_pipeline.sources.opendatasoft import OpendatasoftAdapter
from lieudit_pipeline.sources.wikidata import (
    LABELS_QUERY,
    NAMESAKE_PROPERTIES,
    QUERIES,
    WIKIDATA,
)

pytestmark = pytest.mark.live

PARIS_DATASETS = [
    adapter for adapter in ADAPTERS.values() if isinstance(adapter, OpendatasoftAdapter)
]

# Variables that the adapter reads, when a query gives any row.
VARIABLES = {
    "references": {"item", "reference"},
    "classes": {"item", "class"},
    "locations": {"item", "label", "coordinates"},
    "P571": {"item", "time", "precision"},
    "P576": {"item", "time", "precision"},
    "labels": {"value", "label", "language"},
    **{name: {"person", "value"} for name in NAMESAKE_PROPERTIES},
    "namesake_P569": {"person", "time", "precision"},
    "namesake_P570": {"person", "time", "precision"},
}


def test_merimee_header_holds_the_fields(live_client: httpx2.Client, tmp_path: Path) -> None:
    """AC-LIVE-01"""
    with live_client.stream("GET", MERIMEE.url) as response:
        response.raise_for_status()
        header = next(response.iter_lines())
    (tmp_path / FILE_NAME).write_text(f"{header}\n", encoding="utf-8")

    assert list(MERIMEE.records(tmp_path)) == []


@pytest.mark.parametrize("adapter", PARIS_DATASETS, ids=lambda adapter: adapter.source.id)
def test_paris_exports_hold_the_fields(
    adapter: OpendatasoftAdapter, live_client: httpx2.Client, tmp_path: Path
) -> None:
    """AC-LIVE-01"""
    response = live_client.get(adapter.url, params={"limit": 2}).raise_for_status()
    (tmp_path / f"{adapter.dataset}.{adapter.format}").write_bytes(response.content)

    assert len(list(islice(adapter.records(tmp_path), 2))) == 2


@pytest.mark.parametrize("name", [*QUERIES, "labels"])
def test_wikidata_answers_each_query(name: str, live_client: httpx2.Client, tmp_path: Path) -> None:
    """AC-LIVE-01"""
    query = QUERIES.get(name) or LABELS_QUERY.replace("%VALUES%", "wd:Q90")
    path = tmp_path / f"{name}.json"
    WIKIDATA.run_query(live_client, f"{query} LIMIT 3", path)

    rows = json.loads(path.read_bytes())["results"]["bindings"]
    expected = VARIABLES.get(name, {"item", "value"})
    assert rows
    assert all(expected <= row.keys() for row in rows)
