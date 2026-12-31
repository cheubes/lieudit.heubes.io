"""AC-LIVE-06: Wikidata and Wikimedia Commons still give the photos of the monuments."""

import httpx2
import pytest

from lieudit_pipeline.photos import find_defect
from lieudit_pipeline.sources.commons import fetch_files, fetch_images

pytestmark = pytest.mark.live

NOTRE_DAME = "PA00086250"


def test_a_known_monument_has_a_photo_and_its_credit(live_client: httpx2.Client) -> None:
    """AC-LIVE-06"""
    [name, *_] = fetch_images(live_client)[NOTRE_DAME]
    file = fetch_files(live_client, [name])[name]

    assert file.author
    assert find_defect(file) is None
    assert live_client.head(file.download_url).headers["content-type"] == file.mime
