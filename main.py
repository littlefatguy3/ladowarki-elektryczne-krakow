"""Punkt wejścia projektu.

    python main.py pobierz [miasto]   - dane z OpenStreetMap
    python main.py import [plik]      - dane z pliku overpass-turbo (domyślnie data/export.geojson)
    python main.py baza [csv]         - budowa bazy SQLite + warstwa GeoJSON
    python main.py api                - REST API i mapa: http://127.0.0.1:5000
"""
import sys
from pathlib import Path

# kod aplikacji leży w src/ - dodajemy go do ścieżki importu
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ladowarki.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
