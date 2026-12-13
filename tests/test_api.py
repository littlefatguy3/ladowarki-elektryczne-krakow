"""Testy API na prawdziwych danych. Oczekiwane wyniki są liczone z danych wejściowych,
a nie wpisane na sztywno - testy działają dla dowolnego aktualnego eksportu."""
from collections import Counter

import pytest

from ladowarki.geo import haversine_m

RYNEK = {"lat": 50.0614, "lon": 19.9372}


def distance_from_rynek(station) -> float:
    return haversine_m(RYNEK["lat"], RYNEK["lon"], station.lat, station.lon)


def test_export_contains_stations(stations):
    assert len(stations) > 0


def test_list_all_stations(client, stations):
    response = client.get("/stacje")
    assert response.status_code == 200
    assert len(response.json) == len(stations)


def test_filter_by_operator(client, stations):
    operator, expected = Counter(s.operator for s in stations).most_common(1)[0]
    result = client.get("/stacje", query_string={"operator": operator}).json
    assert len(result) == expected
    assert all(s["operator"] == operator for s in result)


@pytest.mark.parametrize("connector", ["CCS", "Type2", "CHAdeMO"])
def test_filter_by_connector(client, stations, connector):
    expected = sum(connector in s.zlacza.split(";") for s in stations)
    result = client.get("/stacje", query_string={"zlacze": connector}).json
    assert len(result) == expected
    assert all(connector in s["zlacza"].split(";") for s in result)


def test_filter_by_min_power(client, stations):
    expected = sum(s.moc_kw >= 50 for s in stations)
    result = client.get("/stacje?min_moc=50").json
    assert len(result) == expected
    assert all(s["moc_kw"] >= 50 for s in result)


def test_geojson_is_feature_collection(client, stations):
    data = client.get("/stacje.geojson").json
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == len(stations)
    assert all(f["geometry"]["type"] == "Point" for f in data["features"])


def test_geojson_download_header(client):
    response = client.get("/stacje.geojson?pobierz=1")
    assert "attachment" in response.headers["Content-Disposition"]


def test_csv_download(client, stations):
    response = client.get("/stacje.csv")
    lines = response.get_data(as_text=True).strip().splitlines()
    assert response.mimetype == "text/csv"
    assert len(lines) == len(stations) + 1  # nagłówek + stacje


def test_single_station_and_missing_station(client, stations):
    assert client.get("/stacje/1").json["nazwa"] == stations[0].nazwa
    missing = client.get(f"/stacje/{len(stations) + 1000}")
    assert missing.status_code == 404
    assert "blad" in missing.json


def test_statistics(client, stations):
    stats = client.get("/statystyki").json
    assert stats["liczba_stacji"] == len(stations)
    assert stats["liczba_punktow_ladowania"] == sum(s.liczba_punktow for s in stations)
    assert stats["maks_moc_kw"] == max(s.moc_kw for s in stations)
    assert sum(o["stacje"] for o in stats["wg_operatorow"]) == len(stations)
    assert sum(k["stacje"] for k in stats["wg_kategorii_mocy"]) == len(stations)


def test_nearest_stations_match_manual_calculation(client, stations):
    count = min(3, len(stations))
    result = client.get("/najblizsze", query_string={**RYNEK, "n": count}).json
    distances = [s["odleglosc_m"] for s in result["stacje"]]
    expected = sorted(round(distance_from_rynek(s)) for s in stations)[:count]
    assert distances == expected


def test_nearest_respects_connector_filter(client):
    result = client.get("/najblizsze", query_string={**RYNEK, "n": 5, "zlacze": "CCS"}).json
    assert all("CCS" in s["zlacza"].split(";") for s in result["stacje"])


def test_within_radius_matches_manual_calculation(client, stations):
    radius_m = 1500
    result = client.get("/w-promieniu", query_string={**RYNEK, "r": radius_m}).json
    expected = sum(round(distance_from_rynek(s)) <= radius_m for s in stations)
    assert result["liczba"] == expected
    assert all(s["odleglosc_m"] <= radius_m for s in result["stacje"])


def test_invalid_parameters_return_400(client):
    assert client.get("/najblizsze?lat=abc&lon=19.9").status_code == 400
    assert client.get("/najblizsze?lat=50").status_code == 400
    assert client.get("/najblizsze?lat=50&lon=19.9&n=0").status_code == 400
    assert client.get("/stacje?min_moc=duzo").status_code == 400


def test_dashboard_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Stacje ładowania" in response.get_data(as_text=True)
