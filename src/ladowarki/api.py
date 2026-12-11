"""REST API stacji ładowania (Flask) + strona z mapą i wykresem."""
import csv
import io
from pathlib import Path

from flask import Flask, Response, abort, current_app, g, jsonify, render_template, request

from .database import connect, to_feature

MAX_RESULTS = 50


def create_app(db_path: Path) -> Flask:
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    app.json.ensure_ascii = False  # polskie znaki w odpowiedziach JSON

    app.teardown_appcontext(_close_db)
    app.register_error_handler(400, _error_response)
    app.register_error_handler(404, _error_response)
    _register_routes(app)
    return app


def _db():
    if "db" not in g:
        g.db = connect(current_app.config["DB_PATH"])
    return g.db


def _close_db(_exception) -> None:
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def _error_response(error):
    return jsonify({"blad": error.description}), error.code


# ---------- parametry zapytań ----------

def _filters() -> tuple[str, list]:
    """Buduje klauzulę WHERE z parametrów ?operator=, ?zlacze=, ?min_moc=, ?calodobowe=1."""
    conditions, params = [], []
    if operator := request.args.get("operator"):
        conditions.append("operator = ?")
        params.append(operator)
    if connector := request.args.get("zlacze"):
        # złącza są zapisane jako 'CCS;Type2' - dopisujemy średniki, żeby 'CCS' nie pasowało do 'XCCS'
        conditions.append("(';' || zlacza || ';') LIKE ?")
        params.append(f"%;{connector};%")
    if "min_moc" in request.args:
        conditions.append("moc_kw >= ?")
        params.append(_float_arg("min_moc"))
    if request.args.get("calodobowe") == "1":
        conditions.append("dostep_24h = 1")
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    return where, params


def _float_arg(name: str, default: float | None = None) -> float:
    raw = request.args.get(name)
    if raw is None and default is not None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        abort(400, description=f"Parametr {name} musi być liczbą")


def _point_arg() -> tuple[float, float]:
    if "lat" not in request.args or "lon" not in request.args:
        abort(400, description="Podaj parametry lat i lon")
    lat, lon = _float_arg("lat"), _float_arg("lon")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        abort(400, description="Współrzędne poza zakresem")
    return lat, lon


def _filtered_stations() -> list[dict]:
    where, params = _filters()
    return [dict(row) for row in _db().execute(f"SELECT * FROM v_stacje {where} ORDER BY id", params)]


def _as_download(response: Response, filename: str) -> Response:
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response


# ---------- endpointy ----------

def _register_routes(app: Flask) -> None:

    @app.get("/")
    def dashboard():
        return render_template("mapa.html")

    @app.get("/api")
    def api_index():
        return jsonify({
            "nazwa": "Mini-API stacji ładowania EV - Kraków",
            "endpointy": [
                "/stacje", "/stacje.geojson", "/stacje.csv", "/stacje/<id>", "/statystyki",
                "/najblizsze?lat=..&lon=..&n=3", "/w-promieniu?lat=..&lon=..&r=1000",
            ],
            "filtry": ["operator", "zlacze", "min_moc", "calodobowe=1"],
        })

    @app.get("/stacje")
    def stations():
        return jsonify(_filtered_stations())

    @app.get("/stacje.geojson")
    def stations_geojson():
        collection = {"type": "FeatureCollection", "features": [to_feature(s) for s in _filtered_stations()]}
        response = jsonify(collection)
        if request.args.get("pobierz") == "1":
            _as_download(response, "ladowarki.geojson")
        return response

    @app.get("/stacje.csv")
    def stations_csv():
        rows = _filtered_stations()
        buffer = io.StringIO()
        if rows:
            writer = csv.DictWriter(buffer, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        response = Response(buffer.getvalue(), mimetype="text/csv; charset=utf-8")
        return _as_download(response, "ladowarki.csv")

    @app.get("/stacje/<int:station_id>")
    def station(station_id: int):
        row = _db().execute("SELECT * FROM v_stacje WHERE id = ?", (station_id,)).fetchone()
        if row is None:
            abort(404, description="Nie ma stacji o takim id")
        return jsonify(dict(row))

    @app.get("/statystyki")
    def statistics():
        summary = _db().execute("""
            SELECT COUNT(*) AS liczba_stacji,
                   SUM(liczba_punktow) AS liczba_punktow_ladowania,
                   ROUND(AVG(liczba_punktow), 1) AS srednio_punktow_na_stacje,
                   ROUND(AVG(NULLIF(moc_kw, 0)), 1) AS srednia_moc_kw,
                   MAX(moc_kw) AS maks_moc_kw,
                   SUM(dostep_24h) AS stacje_calodobowe
            FROM v_stacje""").fetchone()
        by_operator = _db().execute("""
            SELECT operator, COUNT(*) AS stacje, SUM(liczba_punktow) AS punkty
            FROM v_stacje GROUP BY operator ORDER BY stacje DESC, operator""").fetchall()
        by_category = _db().execute("""
            SELECT kategoria, COUNT(*) AS stacje
            FROM v_stacje GROUP BY kategoria ORDER BY stacje DESC""").fetchall()
        return jsonify({
            **dict(summary),
            "wg_operatorow": [dict(row) for row in by_operator],
            "wg_kategorii_mocy": [dict(row) for row in by_category],
        })

    @app.get("/najblizsze")
    def nearest():
        lat, lon = _point_arg()
        count = int(_float_arg("n", default=3))
        if not 1 <= count <= MAX_RESULTS:
            abort(400, description=f"n musi być w zakresie 1-{MAX_RESULTS}")
        where, params = _filters()
        rows = _db().execute(f"""
            SELECT *, ROUND(dystans(?, ?, lat, lon)) AS odleglosc_m
            FROM v_stacje {where} ORDER BY odleglosc_m LIMIT ?""", [lat, lon, *params, count])
        return jsonify({"punkt": {"lat": lat, "lon": lon}, "stacje": [dict(row) for row in rows]})

    @app.get("/w-promieniu")
    def within_radius():
        lat, lon = _point_arg()
        radius_m = _float_arg("r", default=1000)
        if radius_m <= 0:
            abort(400, description="Promień r musi być dodatni")
        rows = _db().execute("""
            SELECT * FROM (SELECT *, ROUND(dystans(?, ?, lat, lon)) AS odleglosc_m FROM v_stacje)
            WHERE odleglosc_m <= ? ORDER BY odleglosc_m""", (lat, lon, radius_m)).fetchall()
        return jsonify({
            "punkt": {"lat": lat, "lon": lon},
            "promien_m": radius_m,
            "liczba": len(rows),
            "stacje": [dict(row) for row in rows],
        })
