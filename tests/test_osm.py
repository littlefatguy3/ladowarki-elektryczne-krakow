import json

from ladowarki.osm import capacity, connectors, max_power_kw, station_from_tags
from ladowarki.sources import read_overpass_export

TAGS = {
    "amenity": "charging_station",
    "name": "Lidl Mogilska",
    "operator": "Lidl",
    "capacity": "2",
    "socket:type2": "1",
    "socket:type2:output": "22 kW",
    "socket:type2_combo": "1",
    "socket:type2_combo:output": "60 kW",
    "opening_hours": "24/7",
}


def test_max_power_takes_highest_output():
    assert max_power_kw(TAGS) == 60


def test_max_power_without_tags_is_zero():
    assert max_power_kw({}) == 0


def test_connectors_are_listed_once():
    assert connectors({"socket:type2": "1", "socket:type2_cable": "1", "socket:chademo": "1"}) == "Type2;CHAdeMO"


def test_capacity_defaults_to_one():
    assert capacity({}) == 1
    assert capacity({"capacity": "4"}) == 4


def test_station_from_tags():
    station = station_from_tags(1, TAGS, 50.07, 19.98)
    assert station.nazwa == "Lidl Mogilska"
    assert station.zlacza == "Type2;CCS"
    assert station.dostep_24h == 1


def test_station_without_name_uses_operator():
    station = station_from_tags(7, {"network": "GreenWay"}, 50.0, 19.9)
    assert station.nazwa == "Stacja 7"
    assert station.operator == "GreenWay"


def test_read_overpass_export_skips_other_objects(tmp_path):
    export = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": TAGS,
             "geometry": {"type": "Point", "coordinates": [19.98, 50.07]}},
            {"type": "Feature", "properties": {"amenity": "charging_station"},
             "geometry": {"type": "Polygon", "coordinates": [[[19.9, 50.0], [19.92, 50.0], [19.92, 50.02], [19.9, 50.02]]]}},
            {"type": "Feature", "properties": {"amenity": "parking"},
             "geometry": {"type": "Point", "coordinates": [19.9, 50.0]}},
        ],
    }
    path = tmp_path / "export.geojson"
    path.write_text(json.dumps(export), encoding="utf-8")

    stations = read_overpass_export(path)

    assert len(stations) == 2
    assert (stations[1].lat, stations[1].lon) == (50.01, 19.91)
