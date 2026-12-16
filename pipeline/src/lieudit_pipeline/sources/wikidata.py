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

# The endpoint now and then refuses or cuts short a query that succeeds a moment later
# (ADR-0034, ADR-0049).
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
NAMESAKE_PROPERTIES = tuple(name for name in QUERIES if re.fullmatch(r"namesake_P\d+", name))
# Occupations and positions take the form of the gender of the person (ADR-0048).
GENDERS = {"Q6581072": "female", "Q1052281": "female", "Q6581097": "male", "Q2449503": "male"}

Statements = dict[str, list[dict[str, str]]]


@dataclass(frozen=True)
class WikidataAdapter:
    """Items of Paris that are a listed monument or a street, with their statements.

    The humans that these items are named after come as records of their own, of kind
    "namesake", that the items list.
    """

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
                for name in (*PROPERTIES, "namesakes", *NAMESAKE_PROPERTIES)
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
        for attempt in range(1, ATTEMPTS):
            try:
                return self._save_complete(client, request, path)
            except (httpx2.HTTPStatusError, httpx2.TransportError, SourceFormatError) as error:
                if isinstance(error, httpx2.HTTPStatusError):
                    if error.response.status_code not in TRANSIENT_STATUSES:
                        raise
                    reason = f"HTTP {error.response.status_code}"
                else:
                    reason = type(error).__name__
                logger.warning("%s: %s, attempt %d", path.stem, reason, attempt)
                time.sleep(self.retry_delay_seconds)
        return self._save_complete(client, request, path)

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

        namesakes: defaultdict[str, set[str]] = defaultdict(set)
        genders = {}
        for row in self._bindings(directory / "namesakes.json"):
            namesakes[row["item"]].add(row["value"])
            if gender := GENDERS.get(row.get("gender", "")):
                genders[row["value"]] = gender

        labels = self._labels(directory)
        statements = self._statements(directory, PROPERTIES, "item", labels)
        items = sorted(references.keys() | (street_items & locations.keys()))
        for item in items:
            location = locations.get(item, {})
            yield SourceRecord(
                source_id=self.source.id,
                record_id=item,
                fields={
                    "kind": "item",
                    "label": location.get("label"),
                    "coordinates": location.get("coordinates"),
                    "merimee_references": references.get(item, []),
                    "statements": statements.get(item, {}),
                    "namesakes": sorted(namesakes.get(item, ())),
                },
            )

        persons = self._statements(directory, NAMESAKE_PROPERTIES, "person", labels, gendered=True)
        for person in sorted(set().union(*(namesakes.get(item, set()) for item in items))):
            yield SourceRecord(
                source_id=self.source.id,
                record_id=person,
                fields={
                    "kind": "namesake",
                    "label": labels["fr"].get(person) or labels["mul"].get(person),
                    "gender": genders.get(person),
                    "statements": persons.get(person, {}),
                },
            )

    def _save_complete(
        self, client: httpx2.Client, request: httpx2.Request, path: Path
    ) -> ManifestFile:
        saved = save_response(client, request, path)
        # The endpoint can answer 200 with a truncated document.
        self._bindings(path)
        time.sleep(self.pause_seconds)
        return saved

    def _labels(self, directory: Path) -> dict[str, dict[str, str]]:
        """The labels of the values by language, and their French "female" and "male" forms."""
        labels: dict[str, dict[str, str]] = {"fr": {}, "mul": {}, "female": {}, "male": {}}
        for path in directory.glob("labels-*.json"):
            for row in self._bindings(path):
                labels[row["language"]][row["value"]] = row["label"]
        return labels

    def _statements(
        self,
        directory: Path,
        names: tuple[str, ...],
        subject: str,
        labels: dict[str, dict[str, str]],
        *,
        gendered: bool = False,
    ) -> dict[str, Statements]:
        """Map each subject to its statements by property, with the label of their value."""
        label_of = {**labels["mul"], **labels["fr"]}
        statements: defaultdict[str, Statements] = defaultdict(dict)
        for name in names:
            # The endpoint answers in any order, and this order numbers the facts.
            rows = sorted(
                self._bindings(directory / f"{name}.json"), key=lambda row: sorted(row.items())
            )
            for row in rows:
                statement = {key: value for key, value in row.items() if key != subject}
                value = row.get("value", "")
                if label := label_of.get(value):
                    statement["label"] = label
                for gender in ("female", "male") if gendered else ():
                    if form := labels[gender].get(value):
                        statement[f"{gender}_label"] = form
                property_id = name.removeprefix("namesake_")
                statements[row[subject]].setdefault(property_id, []).append(statement)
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
