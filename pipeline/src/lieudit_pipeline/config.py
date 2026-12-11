from importlib.metadata import version
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
RAW_DIRECTORY = REPOSITORY_ROOT / "data" / "raw"
DATABASE_PATH = REPOSITORY_ROOT / "data" / "work" / "lieudit.duckdb"
EXCLUSIONS_PATH = REPOSITORY_ROOT / "data" / "published" / "exclusions.yml"

REPOSITORY_URL = "https://github.com/cheubes/lieudit.heubes.io"
USER_AGENT = f"lieudit.heubes.io/{version('lieudit-pipeline')} (+{REPOSITORY_URL})"
DOWNLOAD_TIMEOUT_SECONDS = 120.0

# Eligibility (ADR-0029) and attachment of the Wikidata streets (ADR-0028).
MINIMUM_NARRATIVE_CHARACTERS = 200
MAXIMUM_STREET_DISTANCE_METERS = 100.0
