"""Ścieżki i ustawienia projektu. Wartości można nadpisać zmiennymi środowiskowymi (np. w Dockerze)."""
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("LADOWARKI_DATA_DIR", PROJECT_DIR / "data"))

STATIONS_CSV = DATA_DIR / "ladowarki.csv"
DATABASE_PATH = Path(os.environ.get("LADOWARKI_DB", DATA_DIR / "ladowarki.sqlite"))
GEOJSON_PATH = DATA_DIR / "ladowarki.geojson"
OVERPASS_EXPORT = DATA_DIR / "export.geojson"

API_HOST = os.environ.get("API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("API_PORT", "5000"))
API_DEBUG = os.environ.get("API_DEBUG", "1") == "1"
