"""Baza SQLite/SpatiaLite: schemat, import z CSV i eksport warstwy GeoJSON dla QGIS."""
import csv
import json
import logging
import sqlite3
from pathlib import Path

from .geo import haversine_m

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE operatorzy (
    id    INTEGER PRIMARY KEY,
    nazwa TEXT UNIQUE NOT NULL
);
CREATE TABLE stacje (
    id             INTEGER PRIMARY KEY,
    nazwa          TEXT NOT NULL,
    operator_id    INTEGER REFERENCES operatorzy(id),
    dzielnica      TEXT,
    lat            REAL NOT NULL,
    lon            REAL NOT NULL,
    liczba_punktow INTEGER,
    moc_kw         REAL,
    zlacza         TEXT,
    dostep_24h     INTEGER
);
CREATE INDEX idx_stacje_latlon ON stacje(lat, lon);
CREATE VIEW v_stacje AS
    SELECT s.id, s.nazwa, o.nazwa AS operator, s.dzielnica, s.lat, s.lon,
           s.liczba_punktow, s.moc_kw, s.zlacza, s.dostep_24h,
           CASE WHEN s.moc_kw >= 150 THEN 'ultraszybka'
                WHEN s.moc_kw >= 50  THEN 'szybka'
                WHEN s.moc_kw > 0    THEN 'wolna (AC)'
                ELSE 'brak danych' END AS kategoria
    FROM stacje s LEFT JOIN operatorzy o ON o.id = s.operator_id;
"""


def connect(db_path: Path) -> sqlite3.Connection:
    """Połączenie z bazą z funkcją dystans() dostępną w zapytaniach SQL."""
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.create_function("dystans", 4, haversine_m, deterministic=True)
    return connection


def read_csv(csv_path: Path) -> list[dict]:
    with open(csv_path, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def build_database(csv_path: Path, db_path: Path) -> int:
    """Tworzy bazę od nowa na podstawie pliku CSV. Zwraca liczbę wczytanych stacji."""
    rows = read_csv(csv_path)
    db_path.unlink(missing_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.executescript(SCHEMA)
        for row in rows:
            _insert_station(connection, row)
        # InitSpatialMetadata otwiera własną transakcję, więc dane muszą być już zatwierdzone
        connection.commit()
        _add_spatialite_geometry(connection)
    connection.close()
    return len(rows)


def _insert_station(connection: sqlite3.Connection, row: dict) -> None:
    connection.execute("INSERT OR IGNORE INTO operatorzy(nazwa) VALUES (?)", (row["operator"],))
    operator_id = connection.execute(
        "SELECT id FROM operatorzy WHERE nazwa = ?", (row["operator"],)
    ).fetchone()[0]
    connection.execute(
        "INSERT INTO stacje VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            int(row["id"]), row["nazwa"], operator_id, row["dzielnica"],
            float(row["lat"]), float(row["lon"]), int(row["liczba_punktow"] or 1),
            float(row["moc_kw"] or 0), row["zlacza"], int(row["dostep_24h"] or 0),
        ),
    )


def _add_spatialite_geometry(connection: sqlite3.Connection) -> None:
    """Dodaje kolumnę geometrii i indeks przestrzenny, jeśli rozszerzenie SpatiaLite jest zainstalowane.

    Bez SpatiaLite projekt działa dalej - odległości liczy funkcja dystans() w Pythonie.
    """
    try:
        connection.enable_load_extension(True)
        connection.load_extension("mod_spatialite")
    except (sqlite3.OperationalError, AttributeError):
        log.info("SpatiaLite niedostępny - baza zawiera współrzędne lat/lon.")
        return
    connection.execute("SELECT InitSpatialMetadata(1)")
    connection.execute("SELECT AddGeometryColumn('stacje', 'geom', 4326, 'POINT', 'XY')")
    connection.execute("UPDATE stacje SET geom = MakePoint(lon, lat, 4326)")
    connection.execute("SELECT CreateSpatialIndex('stacje', 'geom')")
    log.info("SpatiaLite: dodano kolumnę geom i indeks przestrzenny.")


def to_feature(row: dict) -> dict:
    """Wiersz z widoku v_stacje -> obiekt GeoJSON Feature."""
    properties = {key: value for key, value in row.items() if key not in ("lat", "lon")}
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [row["lon"], row["lat"]]},
        "properties": properties,
    }


def export_geojson(db_path: Path, geojson_path: Path) -> None:
    with connect(db_path) as connection:
        rows = [dict(row) for row in connection.execute("SELECT * FROM v_stacje ORDER BY id")]
    connection.close()
    collection = {"type": "FeatureCollection", "features": [to_feature(row) for row in rows]}
    geojson_path.write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8")
