"""Testy struktury bazy danych."""
import sqlite3


def table_names(db_path) -> set[str]:
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")
        names = {row[0] for row in rows}
    connection.close()
    return names


def test_schema_has_tables_and_view(db_path):
    assert {"operatorzy", "stacje", "v_stacje"} <= table_names(db_path)


def test_every_station_is_loaded(db_path, stations):
    with sqlite3.connect(db_path) as connection:
        count = connection.execute("SELECT COUNT(*) FROM stacje").fetchone()[0]
    connection.close()
    assert count == len(stations)


def test_operators_are_unique_and_referenced(db_path, stations):
    with sqlite3.connect(db_path) as connection:
        operators = connection.execute("SELECT COUNT(*) FROM operatorzy").fetchone()[0]
        orphans = connection.execute("""
            SELECT COUNT(*) FROM stacje s LEFT JOIN operatorzy o ON o.id = s.operator_id
            WHERE o.id IS NULL""").fetchone()[0]
    connection.close()
    assert operators == len({s.operator for s in stations})
    assert orphans == 0


def test_power_categories(db_path):
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute("SELECT moc_kw, kategoria FROM v_stacje").fetchall()
    connection.close()
    for power, category in rows:
        if power >= 150:
            assert category == "ultraszybka"
        elif power >= 50:
            assert category == "szybka"
        elif power > 0:
            assert category == "wolna (AC)"
        else:
            assert category == "brak danych"
