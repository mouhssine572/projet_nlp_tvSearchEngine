import sqlite3

import pytest

from src.recom_engine.series_rating import (
    DEFAULT_USER,
    count_rated_series,
    delete_rating,
    ensure_rating_tables,
    fetch_rated_series,
    rate_series,
)
from src.utile import count_series, fetch_series_names, print_all_series_names


def columns(db_path, table):
    conn = sqlite3.connect(db_path)
    try:
        return {col[1] for col in conn.execute(f"PRAGMA table_info({table});")}
    finally:
        conn.close()


def test_print_all_series_names():
    db_path = "tests/test_series.db"
    series_names = print_all_series_names(db_path)
    assert isinstance(series_names, list)
    assert len(series_names) > 0  # Teste si des séries sont retournées


def test_fetch_series_names_pagination():
    db_path = "tests/test_series.db"
    all_names = fetch_series_names(db_path)
    assert all_names == sorted(all_names)
    assert count_series(db_path) == len(all_names)
    assert fetch_series_names(db_path, limit=3) == all_names[:3]
    assert fetch_series_names(db_path, limit=3, offset=3) == all_names[3:6]
    assert fetch_series_names(db_path, limit=3, offset=len(all_names)) == []


# --- Tables et migration ---


def test_ensure_rating_tables_cree_les_tables(db_copy):
    ensure_rating_tables(db_copy)
    assert {"user_id", "created_at"} <= columns(db_copy, "users")
    assert {"user_id", "serie_id", "rating", "rated_at"} <= columns(db_copy, "ratings")


def test_migration_des_anciennes_notes(db_copy):
    # La base de test contient encore l'ancienne colonne serie_note (breakingbad noté 8,5)
    assert "serie_note" in columns(db_copy, "series")
    ensure_rating_tables(db_copy)
    assert "serie_note" not in columns(db_copy, "series")
    assert fetch_rated_series(db_copy, DEFAULT_USER) == {"breakingbad": 8.5}


def test_ensure_rating_tables_idempotent(db_copy):
    ensure_rating_tables(db_copy)
    rate_series("dexter", 6, db_copy, "alice")
    ensure_rating_tables(db_copy)  # Ne doit ni échouer ni perdre de notes
    assert fetch_rated_series(db_copy, "alice") == {"dexter": 6}
    assert fetch_rated_series(db_copy, DEFAULT_USER) == {"breakingbad": 8.5}


# --- Notes multi-utilisateurs ---


def test_rate_series(db_copy):
    rate_series("breakingbad", 9, db_copy, "alice")
    assert fetch_rated_series(db_copy, "alice") == {"breakingbad": 9}


def test_rate_series_remplace_la_note(db_copy):
    rate_series("dexter", 4, db_copy, "alice")
    rate_series("dexter", 7, db_copy, "alice")
    assert fetch_rated_series(db_copy, "alice") == {"dexter": 7}


def test_notes_separees_par_utilisateur(db_copy):
    rate_series("dexter", 9, db_copy, "alice")
    rate_series("dexter", 2, db_copy, "bob")
    rate_series("friends", 8, db_copy, "bob")
    assert fetch_rated_series(db_copy, "alice") == {"dexter": 9}
    assert fetch_rated_series(db_copy, "bob") == {"dexter": 2, "friends": 8}
    assert fetch_rated_series(db_copy, "inconnu") == {}


def test_fetch_rated_series_pagination(db_copy):
    for serie, note in [("lost", 5), ("dexter", 9), ("friends", 7)]:
        rate_series(serie, note, db_copy, "alice")
    assert list(fetch_rated_series(db_copy, "alice")) == ["dexter", "friends", "lost"]
    assert fetch_rated_series(db_copy, "alice", limit=2) == {"dexter": 9, "friends": 7}
    assert fetch_rated_series(db_copy, "alice", limit=2, offset=2) == {"lost": 5}
    assert count_rated_series(db_copy, "alice") == 3


def test_delete_rating(db_copy):
    rate_series("dexter", 9, db_copy, "alice")
    rate_series("dexter", 3, db_copy, "bob")
    delete_rating("dexter", db_copy, "alice")
    assert fetch_rated_series(db_copy, "alice") == {}
    assert fetch_rated_series(db_copy, "bob") == {"dexter": 3}  # La note de l'autre utilisateur est conservée


def test_delete_rating_inexistante(db_copy):
    with pytest.raises(LookupError):
        delete_rating("dexter", db_copy, "alice")
