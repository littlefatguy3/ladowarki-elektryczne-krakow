# REST API

Adres bazowy: `http://127.0.0.1:5000` (Docker: `http://localhost:5000`).
Wszystkie odpowiedzi są w JSON; błędy mają postać `{"blad": "opis"}` z kodem 400 lub 404.

| Metoda | Endpoint | Opis |
|---|---|---|
| GET | `/` | strona z mapą, wykresem i statystykami |
| GET | `/api` | lista endpointów |
| GET | `/stacje` | lista stacji (JSON) |
| GET | `/stacje.geojson` | lista stacji (GeoJSON); `?pobierz=1` – pobranie pliku |
| GET | `/stacje.csv` | pobranie listy stacji jako CSV |
| GET | `/stacje/<id>` | jedna stacja |
| GET | `/statystyki` | liczba stacji i punktów, średnia/maks. moc, podział na operatorów i kategorie mocy |
| GET | `/najblizsze?lat=&lon=&n=3` | `n` najbliższych stacji (1–50) z odległością w metrach |
| GET | `/w-promieniu?lat=&lon=&r=1000` | stacje w promieniu `r` metrów |

## Filtry
Działają w `/stacje`, `/stacje.geojson`, `/stacje.csv` i `/najblizsze`:

| Parametr | Przykład | Znaczenie |
|---|---|---|
| `operator` | `?operator=Tauron` | tylko stacje danego operatora |
| `zlacze` | `?zlacze=CCS` | stacje z danym złączem (`CCS`, `Type2`, `CHAdeMO`) |
| `min_moc` | `?min_moc=50` | moc co najmniej 50 kW |
| `calodobowe` | `?calodobowe=1` | tylko stacje czynne 24/7 |

## Kategorie mocy (pole `kategoria`)
- `wolna (AC)` – poniżej 50 kW
- `szybka` – 50–149 kW
- `ultraszybka` – od 150 kW
- `brak danych` – moc nie jest podana w OpenStreetMap

## Zapytania przestrzenne
Odległość liczona jest wzorem haversine. Funkcja `dystans(lat1, lon1, lat2, lon2)` jest
rejestrowana w SQLite, więc sortowanie po odległości odbywa się w SQL, także bez SpatiaLite.
Gdy SpatiaLite jest dostępny, tabela `stacje` ma dodatkowo kolumnę `geom` (POINT, EPSG:4326)
z indeksem przestrzennym, np.:
```sql
SELECT nazwa, ST_Distance(geom, MakePoint(19.9372, 50.0614, 4326), 1) AS metry
FROM stacje ORDER BY metry LIMIT 3;
```

## Przykłady
```bash
curl http://127.0.0.1:5000/statystyki
curl "http://127.0.0.1:5000/najblizsze?lat=50.0614&lon=19.9372&n=3&zlacze=CCS"
curl "http://127.0.0.1:5000/w-promieniu?lat=50.0614&lon=19.9372&r=1500"
curl -o ladowarki.geojson "http://127.0.0.1:5000/stacje.geojson?pobierz=1"
```
