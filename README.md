# Ładowarki EV Kraków – mapa i mini-API stacji ładowania

![Testy](../../actions/workflows/tests.yml/badge.svg)

## Cel projektu
Utworzenie przestrzennej bazy danych ogólnodostępnych stacji ładowania samochodów
elektrycznych w Krakowie, ich wizualizacja w QGIS oraz udostępnienie danych przez proste REST API.

**Problem użytkowy:** kierowca samochodu elektrycznego chce szybko sprawdzić, gdzie jest najbliższa
ładowarka z odpowiednim złączem (np. CCS) i mocą. Analityk miejski chce wiedzieć, ile jest stacji,
kto je obsługuje i które części miasta nie mają szybkiego ładowania.

## Funkcje
- pobranie danych z OpenStreetMap (Overpass API) lub z pliku wyeksportowanego z overpass-turbo.eu,
- baza SQLite/SpatiaLite (tabele `operatorzy`, `stacje`, widok `v_stacje` z kategorią mocy),
- warstwa GeoJSON do QGIS,
- REST API: lista stacji z filtrami, statystyki, najbliższe stacje, stacje w promieniu,
- strona z mapą, wykresem i statystykami oraz pobieraniem danych (GeoJSON, CSV, JSON).

## Wymagania
- Python 3.10+ **albo** Docker Desktop
- biblioteki z `requirements.txt`

## Uruchomienie (Python)
```bash
pip install -r requirements.txt

python main.py pobierz            # dane z OpenStreetMap -> data/ladowarki.csv
# albo: python main.py import data/export.geojson   (plik z overpass-turbo.eu)
python main.py baza               # baza SQLite + data/ladowarki.geojson dla QGIS
python main.py api                # http://127.0.0.1:5000
```


## Uruchomienie (Docker)
```bash
docker compose up --build
```


## Testy
```bash
pytest -v
```


## Struktura repozytorium
```
├── .github/workflows/tests.yml   CI: testy + budowa obrazu Dockera
├── data/                         dane wejściowe (CSV); baza i GeoJSON są generowane
├── docs/                         dokumentacja API, instrukcja QGIS, plan pracy
├── src/ladowarki/
│   ├── config.py                 ścieżki i ustawienia (zmienne środowiskowe)
│   ├── geo.py                    obliczenia przestrzenne (haversine, środek geometrii)
│   ├── osm.py                    model ChargingStation i odczyt tagów OSM
│   ├── sources.py                Overpass API, import eksportu overpass-turbo, zapis CSV
│   ├── database.py               schemat bazy, import CSV, eksport GeoJSON
│   ├── api.py                    REST API (Flask)
│   ├── cli.py                    komendy: pobierz / import / baza / api
│   └── templates/mapa.html       strona z mapą, wykresem i statystykami
├── tests/                        testy pytest
├── main.py                       punkt wejścia
├── Dockerfile, docker-compose.yml
└── requirements.txt
```

## Dokumentacja
- [Baza danych – schemat](docs/BAZA.md)
- [Opis API](docs/API.md)


## Źródło danych
© autorzy OpenStreetMap, licencja ODbL. Część stacji w OSM nie ma podanej mocy lub operatora –
w bazie oznaczone są jako `brak danych` / `nieznany`. Oficjalnym rejestrem stacji w Polsce
jest EIPA prowadzona przez UDT (eipa.udt.gov.pl).
