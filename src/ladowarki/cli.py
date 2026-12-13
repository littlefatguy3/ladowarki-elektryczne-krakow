"""Komendy projektu: pobieranie danych, import, budowa bazy i uruchomienie API."""
import argparse
import logging
from pathlib import Path

from . import config
from .api import create_app
from .database import build_database, export_geojson
from .sources import fetch_from_overpass, read_overpass_export, save_csv

log = logging.getLogger("ladowarki")


def cmd_download(args: argparse.Namespace) -> None:
    log.info("Pobieram stacje ładowania z OpenStreetMap: %s", args.miasto)
    stations = fetch_from_overpass(args.miasto)
    if not stations:
        raise SystemExit("Nie znaleziono stacji - sprawdź nazwę miasta (z polskimi znakami).")
    save_csv(stations, config.STATIONS_CSV)
    log.info("Zapisano %d stacji do %s", len(stations), config.STATIONS_CSV)


def cmd_import(args: argparse.Namespace) -> None:
    path = Path(args.plik)
    if not path.exists():
        raise SystemExit(f"Nie ma pliku {path}. Skopiuj eksport z overpass-turbo do folderu data.")
    stations = read_overpass_export(path)
    if not stations:
        raise SystemExit("W pliku nie ma stacji ładowania (amenity=charging_station).")
    save_csv(stations, config.STATIONS_CSV)
    log.info("Zapisano %d stacji do %s", len(stations), config.STATIONS_CSV)


def cmd_build(args: argparse.Namespace) -> None:
    csv_path = Path(args.csv) if args.csv else config.STATIONS_CSV
    if not csv_path.exists():
        raise SystemExit(f"Brak pliku {csv_path} - najpierw uruchom: python main.py import (albo pobierz)")
    count = build_database(csv_path, config.DATABASE_PATH)
    export_geojson(config.DATABASE_PATH, config.GEOJSON_PATH)
    log.info("Wczytano %d stacji z %s -> %s, %s",
             count, csv_path.name, config.DATABASE_PATH.name, config.GEOJSON_PATH.name)


def cmd_api(_args: argparse.Namespace) -> None:
    if not config.DATABASE_PATH.exists():
        raise SystemExit("Brak bazy - najpierw uruchom: python main.py baza")
    create_app(config.DATABASE_PATH).run(host=config.API_HOST, port=config.API_PORT, debug=config.API_DEBUG)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Mapa i mini-API stacji ładowania EV")
    commands = parser.add_subparsers(dest="komenda", required=True)

    download = commands.add_parser("pobierz", help="pobierz dane z OpenStreetMap (Overpass API)")
    download.add_argument("miasto", nargs="?", default="Kraków")
    download.set_defaults(handler=cmd_download)

    importer = commands.add_parser("import", help="wczytaj plik GeoJSON z overpass-turbo.eu")
    importer.add_argument("plik", nargs="?", default=str(config.OVERPASS_EXPORT))
    importer.set_defaults(handler=cmd_import)

    build = commands.add_parser("baza", help="zbuduj bazę SQLite i warstwę GeoJSON dla QGIS")
    build.add_argument("csv", nargs="?", help="plik CSV (domyślnie data/ladowarki.csv)")
    build.set_defaults(handler=cmd_build)

    api = commands.add_parser("api", help="uruchom REST API i stronę z mapą")
    api.set_defaults(handler=cmd_api)
    return parser


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = build_parser().parse_args(argv)
    args.handler(args)
