import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx2
import pytest
from fakes import SOURCES, FakeWeb

from lieudit_pipeline import cli, config
from lieudit_pipeline.fetch import create_client, fetch_sources, read_manifest
from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.paris_districts import DISTRICTS
from lieudit_pipeline.sources.paris_plaques import PLAQUES
from lieudit_pipeline.sources.wikidata import WikidataAdapter

QUICK_ADAPTERS = [
    *(ADAPTERS[name] for name in ADAPTERS if name != "wikidata"),
    WikidataAdapter(0, 0),
]


def files_under(directory: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(directory)): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def test_stores_each_export_and_describes_it_in_the_manifest(tmp_path: Path) -> None:
    """AC-PIPE-01"""
    before = datetime.now(UTC) - timedelta(seconds=1)

    assert fetch_sources(QUICK_ADAPTERS, FakeWeb().client(), tmp_path) == []

    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert list(manifest) == sorted(ADAPTERS)
    entry = manifest["paris-districts"]
    retrieved_at = datetime.fromisoformat(entry["retrieved_at"])
    assert before <= retrieved_at <= datetime.now(UTC)
    stored = tmp_path / "paris-districts" / retrieved_at.date().isoformat()
    content = (SOURCES / "arrondissements.geojson").read_bytes()
    assert files_under(stored) == {"arrondissements.geojson": content}
    assert entry["license"] == "ODbL 1.0"
    assert entry["files"] == [
        {
            "name": "arrondissements.geojson",
            "url": DISTRICTS.url,
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    ]


def test_records_every_file_of_a_source(tmp_path: Path) -> None:
    """AC-PIPE-01"""
    fetch_sources([WikidataAdapter(0, 0)], FakeWeb().client(), tmp_path)

    entry = read_manifest(tmp_path)["wikidata"]
    stored = files_under(entry.directory(tmp_path))
    assert {file.name: file.sha256 for file in entry.files} == {
        name: hashlib.sha256(content).hexdigest() for name, content in stored.items()
    }


def test_fetching_again_the_same_day_replaces_the_files(tmp_path: Path) -> None:
    web = FakeWeb()
    fetch_sources([DISTRICTS], web.client(), tmp_path)
    changed = (SOURCES / "arrondissements.geojson").read_bytes().replace(b"5\xc3\xa8me", b"V")
    web.answers[DISTRICTS.url] = lambda _: httpx2.Response(200, content=changed)

    assert fetch_sources([DISTRICTS], web.client(), tmp_path) == []

    entry = read_manifest(tmp_path)["paris-districts"]
    assert files_under(tmp_path / "paris-districts") == {
        f"{entry.retrieved_at.date()}/arrondissements.geojson": changed
    }
    assert entry.files[0].sha256 == hashlib.sha256(changed).hexdigest()


def raise_timeout(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("too slow", request=request)


@pytest.mark.parametrize(
    "answer",
    [
        lambda _: httpx2.Response(503),
        raise_timeout,
        lambda _: httpx2.Response(200, content=b'{"type": "FeatureCollection", "features": [{'),
        lambda _: httpx2.Response(200, content=b'{"type": "FeatureCollection", "features": []}'),
        lambda _: httpx2.Response(200, content=b"\x1f\x8b not decompressed"),
    ],
    ids=["http-error", "timeout", "truncated", "empty", "not-text"],
)
def test_failed_download_keeps_the_previous_files_and_entry(
    tmp_path: Path, answer: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-PIPE-02"""
    web = FakeWeb()
    fetch_sources([DISTRICTS, PLAQUES], web.client(), tmp_path)
    previous = files_under(tmp_path)
    monkeypatch.setitem(web.answers, DISTRICTS.url, answer)

    assert fetch_sources([DISTRICTS], web.client(), tmp_path) == ["paris-districts"]

    assert files_under(tmp_path) == previous
    assert not list(tmp_path.rglob(".partial-*"))


def test_a_failed_source_does_not_stop_the_others(tmp_path: Path) -> None:
    web = FakeWeb()
    web.answers[DISTRICTS.url] = lambda _: httpx2.Response(500)

    assert fetch_sources([DISTRICTS, PLAQUES], web.client(), tmp_path) == ["paris-districts"]

    assert list(read_manifest(tmp_path)) == ["paris-plaques"]


@pytest.fixture
def web(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeWeb:
    """The command line, with the synthetic sources and a temporary data directory."""
    fake = FakeWeb()
    monkeypatch.setattr(config, "RAW_DIRECTORY", tmp_path)
    monkeypatch.setattr(cli, "create_client", fake.client)
    monkeypatch.setitem(ADAPTERS, "wikidata", WikidataAdapter(0, 0))
    return fake


def test_command_fetches_every_source(web: FakeWeb, tmp_path: Path) -> None:
    """AC-PIPE-01"""
    assert cli.main(["fetch"]) == 0
    assert read_manifest(tmp_path).keys() == ADAPTERS.keys()


def test_command_fetches_one_source(web: FakeWeb, tmp_path: Path) -> None:
    assert cli.main(["fetch", "--source", "paris-districts"]) == 0
    assert list(read_manifest(tmp_path)) == ["paris-districts"]


def test_command_fails_when_a_source_fails(
    web: FakeWeb, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-PIPE-02"""
    web.answers[DISTRICTS.url] = lambda _: httpx2.Response(500)

    assert cli.main(["fetch"]) == 1
    assert capsys.readouterr().err.endswith("lieudit fetch: failed for paris-districts\n")


def test_client_introduces_itself_and_follows_redirects() -> None:
    with create_client() as client:
        assert client.headers["User-Agent"].startswith("lieudit.heubes.io/")
        assert config.REPOSITORY_URL in client.headers["User-Agent"]
        assert client.follow_redirects
        assert client.timeout.read == 120
