"""Pozyskanie danych o stacjach: Overpass API (OpenStreetMap) lub eksport z overpass-turbo.eu."""
import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

from .geo import centroid
from .osm import ChargingStation, station_from_tags

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "ladowarki-ev-krakow/1.0 (projekt studencki)"


def overpass_query(city: str) -> str:
    return f"""
    [out:json][timeout:60];
    area["name"="{city}"]["boundary"="administrative"]->.a;
    nwr["amenity"="charging_station"](area.a);
    out center tags;
    """


def fetch_from_overpass(city: str) -> list[ChargingStation]:
    """Pobiera stacje ładowania z OpenStreetMap dla podanego miasta."""
    payload = urllib.parse.urlencode({"data": overpass_query(city)}).encode()
    request = urllib.request.Request(OVERPASS_URL, data=payload, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=90) as response:
        elements = json.load(response)["elements"]

    stations = []
    for element in elements:
        # węzły mają lat/lon, drogi i relacje - "center" (dzięki "out center")
        position = element if "lat" in element else element["center"]
        stations.append(
            station_from_tags(len(stations) + 1, element.get("tags", {}), position["lat"], position["lon"])
        )
    return stations


def read_overpass_export(path: Path) -> list[ChargingStation]:
    """Czyta plik GeoJSON wyeksportowany z overpass-turbo.eu."""
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    stations = []
    for feature in features:
        properties = feature.get("properties") or {}
        tags = properties.get("tags", properties)  # starsze eksporty trzymają tagi w "tags"
        if tags.get("amenity") != "charging_station" or not feature.get("geometry"):
            continue
        lat, lon = centroid(feature["geometry"])
        stations.append(station_from_tags(len(stations) + 1, tags, lat, lon))
    return stations


def save_csv(stations: list[ChargingStation], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(ChargingStation.column_names())
        writer.writerows(station.as_row() for station in stations)
