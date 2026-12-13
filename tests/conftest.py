"""Testy działają na zapisanej kopii prawdziwych danych z overpass-turbo (tests/dane/export.geojson).

Kopia leży w repozytorium, dlatego testy dają ten sam wynik lokalnie i w GitHub Actions,
nawet gdy plik w data/ zostanie później pobrany na nowo.
"""
from pathlib import Path

import pytest

from ladowarki.api import create_app
from ladowarki.database import build_database
from ladowarki.osm import ChargingStation
from ladowarki.sources import read_overpass_export, save_csv

TEST_EXPORT = Path(__file__).resolve().parent / "dane" / "export.geojson"


@pytest.fixture(scope="session")
def stations() -> list[ChargingStation]:
    if not TEST_EXPORT.exists():
        pytest.fail(f"Brak danych testowych: skopiuj plik z overpass-turbo do {TEST_EXPORT}")
    return read_overpass_export(TEST_EXPORT)


@pytest.fixture
def db_path(tmp_path: Path, stations: list[ChargingStation]) -> Path:
    csv_path = tmp_path / "ladowarki.csv"
    save_csv(stations, csv_path)
    path = tmp_path / "test.sqlite"
    build_database(csv_path, path)
    return path


@pytest.fixture
def client(db_path: Path):
    app = create_app(db_path)
    app.config["TESTING"] = True
    return app.test_client()
