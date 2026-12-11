from importlib.metadata import version
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
RAW_DIRECTORY = REPOSITORY_ROOT / "data" / "raw"

REPOSITORY_URL = "https://github.com/cheubes/lieudit.heubes.io"
USER_AGENT = f"lieudit.heubes.io/{version('lieudit-pipeline')} (+{REPOSITORY_URL})"
DOWNLOAD_TIMEOUT_SECONDS = 120.0
