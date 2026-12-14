"""AC-LIVE-05: the address search endpoint of the site still answers as the site expects."""

import httpx2
import pytest

pytestmark = pytest.mark.live

# As sent by site/src/map/search.ts.
SEARCH_URL = "https://data.geopf.fr/geocodage/search"
SEARCH_PARAMETERS = {
    "autocomplete": "1",
    "index": "address,poi",
    "citycode": "75056",
    "limit": "5",
}
PARIS_BOUNDS = {"south": 48.80, "north": 48.91, "west": 2.22, "east": 2.47}


def test_address_search_answers_the_beginning_of_a_paris_address(
    live_client: httpx2.Client,
) -> None:
    """AC-LIVE-05"""
    response = live_client.get(
        SEARCH_URL,
        params={**SEARCH_PARAMETERS, "q": "8 place du panth"},
        headers={"Origin": "https://lieudit.heubes.io"},
    ).raise_for_status()

    assert response.headers.get("access-control-allow-origin") == "*"
    first = response.json()["features"][0]
    assert first["properties"]["label"] == "8 Place du Panthéon 75005 Paris"
    lon, lat = first["geometry"]["coordinates"]
    assert PARIS_BOUNDS["south"] <= lat <= PARIS_BOUNDS["north"]
    assert PARIS_BOUNDS["west"] <= lon <= PARIS_BOUNDS["east"]
