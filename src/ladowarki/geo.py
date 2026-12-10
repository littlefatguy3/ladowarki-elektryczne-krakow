"""Proste obliczenia przestrzenne na współrzędnych WGS84 (EPSG:4326)."""
import math

EARTH_RADIUS_M = 6_371_000


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Odległość po powierzchni Ziemi w metrach (wzór haversine)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def centroid(geometry: dict) -> tuple[float, float]:
    """Zwraca (lat, lon) środka geometrii GeoJSON.

    Overpass zwraca stacje jako punkty albo obszary (np. obrys parkingu),
    więc dla poligonu bierzemy średnią z wierzchołków - wystarczająco dokładne
    dla obiektów wielkości kilkudziesięciu metrów.
    """
    if geometry["type"] == "Point":
        lon, lat = geometry["coordinates"][:2]
        return lat, lon

    points: list[list[float]] = []
    _collect_points(geometry["coordinates"], points)
    lat = sum(p[1] for p in points) / len(points)
    lon = sum(p[0] for p in points) / len(points)
    return lat, lon


def _collect_points(coordinates: list, points: list[list[float]]) -> None:
    """Spłaszcza zagnieżdżone listy współrzędnych (LineString, Polygon, MultiPolygon)."""
    if isinstance(coordinates[0], (int, float)):
        points.append(coordinates)
        return
    for part in coordinates:
        _collect_points(part, points)
