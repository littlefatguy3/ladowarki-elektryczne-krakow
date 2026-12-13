import pytest

from ladowarki.geo import centroid, haversine_m


def test_distance_to_same_point_is_zero():
    assert haversine_m(50.06, 19.94, 50.06, 19.94) == 0


def test_distance_krakow_warsaw_is_about_252_km():
    distance = haversine_m(50.0614, 19.9372, 52.2297, 21.0122)
    assert distance == pytest.approx(252_000, rel=0.01)


def test_centroid_of_point():
    assert centroid({"type": "Point", "coordinates": [19.9, 50.0]}) == (50.0, 19.9)


def test_centroid_of_square_polygon():
    square = {"type": "Polygon", "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 2]]]}
    assert centroid(square) == (1.0, 1.0)
