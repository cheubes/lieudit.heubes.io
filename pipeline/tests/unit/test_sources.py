import json
from pathlib import Path

import httpx2
import pytest
from fakes import SOURCES, Answer, FakeWeb, labelled_values, query_name, serve

from lieudit_pipeline.sources import ADAPTERS
from lieudit_pipeline.sources.base import SourceFormatError, SourceRecord
from lieudit_pipeline.sources.merimee import MERIMEE
from lieudit_pipeline.sources.paris_districts import DISTRICTS
from lieudit_pipeline.sources.paris_plaques import PLAQUES
from lieudit_pipeline.sources.paris_streets import CURRENT_STREETS, FORMER_STREETS
from lieudit_pipeline.sources.wikidata import ENDPOINT, QUERIES, WikidataAdapter


def read_fixture(source_id: str) -> list[SourceRecord]:
    return list(ADAPTERS[source_id].records(SOURCES))


def download_wikidata(web: FakeWeb, directory: Path) -> dict[str, SourceRecord]:
    adapter = WikidataAdapter(pause_seconds=0, retry_delay_seconds=0)
    adapter.download(web.client(), directory)
    return {record.record_id: record for record in adapter.records(directory)}


def test_merimee_reads_the_records_of_the_paris_districts_only() -> None:
    records = read_fixture("merimee")

    assert [record.record_id for record in records] == ["PA99000001", "PA99000004"]
    assert records[0].fields.keys() == set(MERIMEE.fields)
    assert records[0].fields["Historique"] == (
        'Bâti pour un marchand de plumes. La cour abrite\nun "puits" sec.'
    )


def test_merimee_reads_fields_longer_than_the_default_limit(tmp_path: Path) -> None:
    long_note = "x" * 200_000
    content = (SOURCES / "merimee.csv").read_text(encoding="utf-8")
    (tmp_path / "merimee.csv").write_text(
        content.replace("12 passage Inventé", long_note), encoding="utf-8"
    )

    records = list(MERIMEE.records(tmp_path))

    assert records[-1].fields["Adresse_forme_editoriale"] == long_note


def test_paris_geojson_records_keep_the_fields_read() -> None:
    plaque, untitled = read_fixture("paris-plaques")
    assert plaque.record_id == "9001"
    assert plaque.fields.keys() == set(PLAQUES.fields)
    assert plaque.fields["retranscription"] == "ICI VÉCUT / ZÉLIE MARTIN / HORLOGÈRE"
    assert untitled.fields["titre"] is None

    [street] = read_fixture("paris-streets")
    assert (street.record_id, street.fields["typo_min"]) == ("9101", "rue Imaginaire")
    assert street.fields.keys() == set(CURRENT_STREETS.fields)
    assert isinstance(street.fields["geometry"], dict)

    [district] = read_fixture("paris-districts")
    assert (district.record_id, district.fields["l_ar"]) == ("5", "5ème Ardt")


def test_paris_csv_ignores_the_byte_order_mark() -> None:
    [former] = read_fixture("paris-streets-former")

    assert former.record_id == "9201"
    assert former.fields == {
        "typo_min": "rue des Essais",
        "historique": "Actuellement rue Imaginaire ; nom changé.",
        "date_voie_ancienne": "1900-01-31",
    }


def test_missing_fields_are_named(tmp_path: Path) -> None:
    collection = json.loads((SOURCES / "arrondissements.geojson").read_text(encoding="utf-8"))
    del collection["features"][0]["properties"]["l_ar"]
    (tmp_path / "arrondissements.geojson").write_text(json.dumps(collection), encoding="utf-8")
    (tmp_path / "merimee.csv").write_text("Reference|Historique\n", encoding="utf-8")

    with pytest.raises(SourceFormatError, match="missing fields: l_ar"):
        list(DISTRICTS.records(tmp_path))
    with pytest.raises(SourceFormatError, match="COG_Insee_lors_de_la_protection"):
        list(MERIMEE.records(tmp_path))


def test_geojson_must_be_a_feature_collection(tmp_path: Path) -> None:
    (tmp_path / "arrondissements.geojson").write_text('{"error": "quota"}', encoding="utf-8")

    with pytest.raises(SourceFormatError, match="not a GeoJSON feature collection"):
        list(DISTRICTS.records(tmp_path))


def test_wikidata_keeps_monuments_and_located_streets(tmp_path: Path) -> None:
    records = download_wikidata(FakeWeb(), tmp_path)

    # Q990003 is a station with the name of the street, Q990004 a street without coordinates.
    assert records.keys() == {"Q990001", "Q990002"}
    assert records["Q990001"].fields["merimee_references"] == ["PA99000001"]
    assert records["Q990002"].fields["label"] == "rue Imaginaire"
    assert records["Q990002"].fields["coordinates"] == "Point(2.3505 48.8505)"


def test_wikidata_statements_carry_the_label_of_their_value(tmp_path: Path) -> None:
    records = download_wikidata(FakeWeb(), tmp_path)

    assert records["Q990001"].fields["statements"] == {
        "P571": [{"time": "1650-01-01T00:00:00Z", "precision": "9"}],
        "P84": [{"value": "Q990011", "label": "Anselme Dupont, architecte"}],
    }
    assert records["Q990002"].fields["statements"] == {
        "P138": [{"value": "http://www.wikidata.org/.well-known/genid/0"}],
        "P551": [
            {"value": "Q990012", "death": "1901-01-01T00:00:00Z", "label": "Zélie Martin"},
            {"value": "Q990013"},
        ],
    }


def test_wikidata_asks_for_labels_in_batches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("lieudit_pipeline.sources.wikidata.LABEL_BATCH_SIZE", 2)
    web = FakeWeb()

    download_wikidata(web, tmp_path)

    names = [query_name(request) for request in web.requests]
    assert names == [*QUERIES, "labels", "labels"]
    assert [labelled_values(request) for request in web.requests[-2:]] == [
        ["Q990011", "Q990012"],
        ["Q990013"],
    ]


def test_wikidata_stops_at_a_truncated_answer(tmp_path: Path) -> None:
    """AC-PIPE-02"""
    web = FakeWeb()

    def truncate_one(request: httpx2.Request) -> httpx2.Response:
        if query_name(request) == "P84":
            return httpx2.Response(200, content=b'{"results": {"bindings": [ {"item"')
        return serve(f"wikidata/{query_name(request)}.json")

    web.answers[ENDPOINT] = truncate_one

    with pytest.raises(SourceFormatError, match=r"P84\.json is not a complete answer"):
        download_wikidata(web, tmp_path)
    assert query_name(web.requests[-1]) == "P84"


def test_wikidata_namesakes_are_records_that_their_items_list(tmp_path: Path) -> None:
    """AC-PIPE-18, AC-PIPE-19"""
    web = FakeWeb()

    def answer(request: httpx2.Request) -> httpx2.Response:
        name = f"wikidata-namesakes/{query_name(request)}.json"
        return serve(name) if (SOURCES / name).exists() else web.answer_query(request)

    web.answers[ENDPOINT] = answer

    records = download_wikidata(web, tmp_path)

    assert records["Q990002"].fields["namesakes"] == ["Q990012"]
    assert records["Q990001"].fields["namesakes"] == ["Q990014"]
    # Q990099, which Q990015 names, is neither a monument nor a street.
    assert "Q990015" not in records
    assert records["Q990012"].fields == {
        "kind": "namesake",
        "label": "Zélie Martin",
        "gender": "female",
        "statements": {
            "P569": [
                {
                    "time": "1850-03-01T00:00:00Z",
                    "precision": "11",
                    "value": "Q990022",
                    "label": "Besançon",
                }
            ],
            "P106": [
                {
                    "value": "Q990021",
                    "label": "horloger ou horlogère",
                    "female_label": "horlogère",
                    "male_label": "horloger",
                }
            ],
        },
    }
    assert records["Q990014"].fields["gender"] == "male"


def fail_first(web: FakeWeb, status: int, times: int) -> None:
    statuses = iter([status] * times)

    def answer(request: httpx2.Request) -> httpx2.Response:
        if failure := next(statuses, None):
            return httpx2.Response(failure)
        return web.answer_query(request)

    web.answers[ENDPOINT] = answer


@pytest.mark.parametrize("status", [429, 502, 503, 504])
def test_wikidata_retries_a_query_refused_for_a_moment(tmp_path: Path, status: int) -> None:
    web = FakeWeb()
    fail_first(web, status, times=2)

    assert download_wikidata(web, tmp_path).keys() == {"Q990001", "Q990002"}
    assert [query_name(request) for request in web.requests[:4]] == [*["references"] * 3, "classes"]


def truncated(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(200, content=b'{"results": {"bindings": [ {"item"')


def reset(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadError("Connection reset by peer", request=request)


@pytest.mark.parametrize("failure", [truncated, reset])
def test_wikidata_retries_a_query_cut_short(tmp_path: Path, failure: Answer) -> None:
    web = FakeWeb()
    failures = iter([failure] * 2)
    web.answers[ENDPOINT] = lambda request: next(failures, web.answer_query)(request)

    assert download_wikidata(web, tmp_path).keys() == {"Q990001", "Q990002"}
    assert [query_name(request) for request in web.requests[:4]] == [*["references"] * 3, "classes"]


def test_wikidata_gives_up_after_three_broken_connections(tmp_path: Path) -> None:
    """AC-PIPE-02"""
    web = FakeWeb()
    web.answers[ENDPOINT] = reset

    with pytest.raises(httpx2.ReadError):
        download_wikidata(web, tmp_path)
    assert len(web.requests) == 3


@pytest.mark.parametrize(("status", "requests"), [(502, 3), (500, 1), (400, 1)])
def test_wikidata_gives_up_after_three_refusals_or_one_real_error(
    tmp_path: Path, status: int, requests: int
) -> None:
    """AC-PIPE-02"""
    web = FakeWeb()
    fail_first(web, status, times=3)

    with pytest.raises(httpx2.HTTPStatusError):
        download_wikidata(web, tmp_path)
    assert len(web.requests) == requests


@pytest.mark.parametrize("source_id", ADAPTERS)
def test_every_source_is_described(source_id: str) -> None:
    source = ADAPTERS[source_id].source

    assert source.id == source_id
    assert source.dataset_url.startswith("https://")
    assert source.record_url_template is None or "{id}" in source.record_url_template


def test_former_streets_are_not_read_as_geojson() -> None:
    assert FORMER_STREETS.url.endswith("/denominations-des-voies-caduques/exports/csv")
