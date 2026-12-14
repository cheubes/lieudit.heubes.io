"""AC-LIVE-02: each map layer of the place page answers a tile request for central Paris."""

import math

import httpx2
import pytest

pytestmark = pytest.mark.live

# As requested by site/src/map/history.ts.
WMTS_URL = "https://data.geopf.fr/wmts"
LAYERS = [
    ("GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2", "image/png", 19),
    ("ORTHOIMAGERY.ORTHOPHOTOS.1950-1965", "image/png", 18),
    ("GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40", "image/jpeg", 15),
]
# Notre-Dame, on the Île de la Cité.
CENTRAL_PARIS = (48.8530, 2.3499)


def tile_of(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """Column and row of the Web Mercator tile holding the point, as in the `PM` matrix set."""
    count = 2**zoom
    column = int((lon + 180) / 360 * count)
    row = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * count)
    return column, row


@pytest.mark.parametrize(("layer", "image_format", "last_zoom"), LAYERS)
def test_map_layer_answers_a_tile_of_central_paris_at_its_last_zoom(
    live_client: httpx2.Client, layer: str, image_format: str, last_zoom: int
) -> None:
    """AC-LIVE-02"""
    column, row = tile_of(*CENTRAL_PARIS, last_zoom)
    response = live_client.get(
        WMTS_URL,
        params={
            "SERVICE": "WMTS",
            "REQUEST": "GetTile",
            "VERSION": "1.0.0",
            "LAYER": layer,
            "STYLE": "normal",
            "TILEMATRIXSET": "PM",
            "FORMAT": image_format,
            "TILEMATRIX": str(last_zoom),
            "TILEROW": str(row),
            "TILECOL": str(column),
        },
        headers={"Origin": "https://lieudit.heubes.io"},
    ).raise_for_status()

    assert response.headers.get("access-control-allow-origin") == "*"
    assert response.headers["content-type"] == image_format
    assert len(response.content) > 0
