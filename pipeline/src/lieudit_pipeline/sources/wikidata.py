import json
import logging
import re
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

import httpx2

from lieudit_pipeline.models import License, ManifestEntry, ManifestFile, Source
from lieudit_pipeline.sources.base import (
    SourceFormatError,
    SourceRecord,
    manifest_entry,
    save_response,
)

logger = logging.getLogger(__name__)

ENDPOINT = "https://query.wikidata.org/sparql"
ENTITY_PREFIX = "http://www.wikidata.org/entity/"
LABEL_BATCH_SIZE = 1000

# The endpoint now and then refuses a query that succeeds a moment later (ADR-0034).
TRANSIENT_STATUSES = frozenset({429, 502, 503, 504})
ATTEMPTS = 3

# Ways one can walk along. Stations are left out: many have the name of a street (ADR-0028).
STREET_CLASSES = frozenset(
    {
        "Q79007",  # rue
        "Q174782",  # place
        "Q7543083",  # avenue
        "Q54114",  # boulevard
        "Q83620",  # voie de communication
        "Q13634881",  # passage
        "Q1320830",  # passage
        "Q207934",  # allée
        "Q12731",  # impasse
        "Q3558430",  # villa
        "Q15070223",  # cité
        "Q3840711",  # quai
        "Q828909",  # quai
        "Q34442",  # route
        "Q703941",  # route privée
        "Q17383262",  # cour
        "Q309250",  # cour d'immeuble
        "Q16544740",  # cours
        "Q5004679",  # chemin
        "Q628179",  # sentier
        "Q1251403",  # ruelle
        "Q62685721",  # rue piétonne
        "Q787113",  # promenade
        "Q88372",  # esplanade
        "Q283977",  # parvis
        "Q2026833",  # square-jardin
        "Q285783",  # carrefour
        "Q1529",  # rond-point
        "Q164419",  # galerie
        "Q12511",  # escalier
        "Q16634966",  # escalier
        "Q12280",  # pont
        "Q1068842",  # passerelle
        "Q1361100",  # passerelle
    }
)

SOURCE = Source(
    id="wikidata",
    name_fr="Wikidata",
    name_en="Wikidata",
    publisher="Wikimedia",
    license=License.CC0,
    record_url_template="https://www.wikidata.org/wiki/{id}",
    dataset_url="https://www.wikidata.org/",
)


def read_queries() -> dict[str, str]:
    text = files("lieudit_pipeline.sources").joinpath("wikidata.sparql").read_text("utf-8")
    _, *parts = re.split(r"^## (\w+)\n", text, flags=re.MULTILINE)
    return {name: query.strip() for name, query in zip(parts[::2], parts[1::2], strict=True)}


QUERIES = read_queries()
LABELS_QUERY = QUERIES.pop("labels")
PROPERTIES = tuple(name for name in QUERIES if re.fullmatch(r"P\d+", name))


@dataclass(frozen=True)
class WikidataAdapter:
    """Items of Paris that are a listed monument or a street, with their statements."""

    pause_seconds: float = 2.0
    retry_delay_seconds: float = 15.0
    source: Source = SOURCE

    def download(self, client: httpx2.Client, destination: Path) -> ManifestEntry:
        saved = [
            self.run_query(client, query, destination / f"{name}.json")
            for name, query in QUERIES.items()
        ]
        values = sorted(
            {
                row["value"]
                for name in PROPERTIES
                for row in self._bindings(destination / f"{name}.json")
                if re.fullmatch(r"Q\d+", row.get("value", ""))
            }
        )
        for start in range(0, len(values), LABEL_BATCH_SIZE):
            batch = " ".join(f"wd:{value}" for value in values[start : start + LABEL_BATCH_SIZE])
            path = destination / f"labels-{start // LABEL_BATCH_SIZE + 1}.json"
            saved.append(self.run_query(client, LABELS_QUERY.replace("%VALUES%", batch), path))
        return manifest_entry(self.source, saved)

    def run_query(self, client: httpx2.Client, query: str, path: Path) -> ManifestFile:
        request = client.build_request(
            "POST",
            ENDPOINT,
            data={"query": query},
            headers={"Accept": "application/sparql-results+json"},
        )
        saved = self._save_with_retries(client, request, path)
        # A query that runs out of time can answer 200 with a truncated document.
        self._bindings(path)
        time.sleep(self.pause_seconds)
        return saved

    def records(self, directory: Path) -> Iterator[SourceRecord]:
        references: defaultdict[str, list[str]] = defaultdict(list)
        for row in self._bindings(directory / "references.json"):
            references[row["item"]].append(row["reference"])

        street_items = {
            row["item"]
            for row in self._bindings(directory / "classes.json")
            if row["class"] in STREET_CLASSES
        }
        locations: dict[str, dict[str, str]] = {}
        for row in self._bindings(directory / "locations.json"):
            locations.setdefault(row["item"], row)

        statements = self._statements(directory)
        for item in sorted(references.keys() | (street_items & locations.keys())):
            location = locations.get(item, {})
            yield SourceRecord(
                source_id=self.source.id,
                record_id=item,
                fields={
                    "label": location.get("label"),
                    "coordinates": location.get("coordinates"),
                    "merimee_references": references.get(item, []),
                    "statements": statements.get(item, {}),
                },
            )

    def _save_with_retries(
        self, client: httpx2.Client, request: httpx2.Request, path: Path
    ) -> ManifestFile:
        for attempt in range(1, ATTEMPTS):
            try:
                return save_response(client, request, path)
            except httpx2.HTTPStatusError as error:
                status = error.response.status_code
                if status not in TRANSIENT_STATUSES:
                    raise
                logger.warning("%s: HTTP %d, attempt %d", path.stem, status, attempt)
                time.sleep(self.retry_delay_seconds)
        return save_response(client, request, path)

    def _statements(self, directory: Path) -> dict[str, dict[str, list[dict[str, str]]]]:
        """Map each item to its statements by property, with the label of their value."""
        labels: dict[str, dict[str, str]] = {"fr": {}, "mul": {}}
        for path in directory.glob("labels-*.json"):
            for row in self._bindings(path):
                labels[row["language"]][row["value"]] = row["label"]
        label_of = {**labels["mul"], **labels["fr"]}

        statements: defaultdict[str, dict[str, list[dict[str, str]]]] = defaultdict(dict)
        for name in PROPERTIES:
            for row in self._bindings(directory / f"{name}.json"):
                statement = {key: value for key, value in row.items() if key != "item"}
                if label := label_of.get(row.get("value", "")):
                    statement["label"] = label
                statements[row["item"]].setdefault(name, []).append(statement)
        return dict(statements)

    def _bindings(self, path: Path) -> list[dict[str, str]]:
        try:
            rows = json.loads(path.read_bytes())["results"]["bindings"]
        except (ValueError, KeyError, TypeError) as error:
            raise SourceFormatError(f"{path.name} is not a complete answer") from error
        return [
            {key: cell["value"].removeprefix(ENTITY_PREFIX) for key, cell in row.items()}
            for row in rows
        ]


WIKIDATA = WikidataAdapter()
