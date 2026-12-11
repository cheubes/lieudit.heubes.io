import csv
from collections.abc import Iterator
from pathlib import Path

import httpx2

from lieudit_pipeline.models import License, ManifestEntry, Source
from lieudit_pipeline.sources.base import (
    SourceRecord,
    manifest_entry,
    require_fields,
    save_response,
)

# One field of the national export is 129,049 characters long, close to the default limit (131,072).
FIELD_SIZE_LIMIT = 10_000_000
FILE_NAME = "merimee.csv"
INSEE_CODE = "COG_Insee_lors_de_la_protection"
PARIS_INSEE_CODES = frozenset(str(75100 + number) for number in range(1, 21))


class MerimeeAdapter:
    """The national export of historic monuments, of which only Paris is read."""

    url = "https://www.data.gouv.fr/api/1/datasets/r/3a52af4a-f9da-4dcc-8110-b07774dfb3bc"
    identifier = "Reference"
    fields = (
        "Titre_editorial_de_la_notice",
        "Autre_appellation_de_l_edifice",
        "Adresse_forme_editoriale",
        "coordonnees_au_format_WGS84",
        "Siecle_de_la_campagne_principale_de_construction",
        "Siecle_de_campagne_secondaire_de_construction",
        "Datation_de_l_edifice",
        "Auteur_de_l_edifice",
        "Personnes_liees_a_l_edifice",
        "Historique",
        "Description_de_l_edifice",
        "Date_et_typologie_de_la_protection",
        "Precision_de_la_protection",
    )
    source = Source(
        id="merimee",
        name_fr="Base Mérimée",
        name_en="Mérimée database",
        publisher="Ministère de la Culture, Monuments historiques",
        license=License.LICENCE_OUVERTE,
        record_url_template="https://pop.culture.gouv.fr/notice/merimee/{id}",
        dataset_url="https://www.data.gouv.fr/datasets/immeubles-proteges-au-titre-des-monuments-historiques-2",
    )

    def download(self, client: httpx2.Client, destination: Path) -> ManifestEntry:
        file = save_response(client, client.build_request("GET", self.url), destination / FILE_NAME)
        return manifest_entry(self.source, [file])

    def records(self, directory: Path) -> Iterator[SourceRecord]:
        csv.field_size_limit(FIELD_SIZE_LIMIT)
        with (directory / FILE_NAME).open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file, delimiter="|")
            expected = (self.identifier, INSEE_CODE, *self.fields)
            require_fields(self.source, expected, reader.fieldnames or ())
            for row in reader:
                if row[INSEE_CODE] in PARIS_INSEE_CODES:
                    yield SourceRecord(
                        source_id=self.source.id,
                        record_id=row[self.identifier],
                        fields={name: row[name] for name in self.fields},
                    )


MERIMEE = MerimeeAdapter()
