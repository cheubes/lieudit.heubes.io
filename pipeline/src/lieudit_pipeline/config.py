from importlib.metadata import version
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
RAW_DIRECTORY = REPOSITORY_ROOT / "data" / "raw"
DATABASE_PATH = REPOSITORY_ROOT / "data" / "work" / "lieudit.duckdb"
RUNS_DIRECTORY = REPOSITORY_ROOT / "data" / "work" / "runs"
REVIEWS_DIRECTORY = REPOSITORY_ROOT / "data" / "work" / "reviews"
PUBLISHED_DIRECTORY = REPOSITORY_ROOT / "data" / "published"
VERDICTS_DIRECTORY = REPOSITORY_ROOT / "data" / "published" / "reviews"
EVALUATION_DIRECTORY = REPOSITORY_ROOT / "data" / "eval"
EVALUATION_WORK_DIRECTORY = REPOSITORY_ROOT / "data" / "work" / "eval"
EXCLUSIONS_PATH = REPOSITORY_ROOT / "data" / "published" / "exclusions.yml"
CORRECTIONS_PATH = REPOSITORY_ROOT / "data" / "published" / "corrections.yml"
PHOTO_EXCLUSIONS_PATH = REPOSITORY_ROOT / "data" / "published" / "photo-exclusions.yml"
PHOTO_SHEETS_DIRECTORY = REPOSITORY_ROOT / "data" / "work" / "photos"

REPOSITORY_URL = "https://github.com/cheubes/lieudit.heubes.io"
USER_AGENT = f"lieudit.heubes.io/{version('lieudit-pipeline')} (+{REPOSITORY_URL})"
DOWNLOAD_TIMEOUT_SECONDS = 120.0
# Several districts are written at once, each in its own conversation (ADR-0070).
DATABASE_LOCK_WAIT_SECONDS = 600.0
DATABASE_LOCK_POLL_SECONDS = 1.0

# Eligibility (ADR-0029) and attachment of the Wikidata streets (ADR-0028).
MINIMUM_NARRATIVE_CHARACTERS = 200
MAXIMUM_STREET_DISTANCE_METERS = 100.0

# Photos of the monuments (ADR-0080): longest side of a copy, and of the smallest original.
PHOTO_PIXELS = 960
MINIMUM_PHOTO_PIXELS = 600
PHOTO_QUALITY = 70

# Stories (specs/writing-and-verification.md). The agent definitions hold the same models.
WRITER_MODEL = "claude-sonnet-5-5"
VERIFIER_MODEL = "claude-sonnet-5-5"
WRITER_PROMPT = "writer-2"
RETRY_PROMPT = "retry-1"
VERIFIER_PROMPT = "verifier-2"
# None only in the evaluation of a version without memorial verifier.
MEMORIAL_VERIFIER_PROMPT: str | None = "memorial-verifier-1"
STORIES_PER_BATCH = 10
# Measured in the pilot, verification included.
TOKENS_PER_STORY = 15_000
MAXIMUM_ATTEMPTS = 3
MAXIMUM_TEASER_CHARACTERS = 140
BODY_WORDS = range(40, 161)
MAXIMUM_THEMES = 3

# Reference review of the evaluation set (specs/writing-and-verification.md, section 11).
REVIEW_SAMPLE_SIZE = 50
