import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/recom_engine')))

from utile import print_all_series_names
from noterSerie import ensure_rating_column
from noterSerie import rate_series
from noterSerie import fetch_rated_series

def test_print_all_series_names():
    db_path = 'tests/test_series.db'
    series_names = print_all_series_names(db_path)
    assert isinstance(series_names, list)
    assert len(series_names) > 0  # Teste si des séries sont retournées

def test_ensure_rating_column():
    try:
        db_path = 'tests/test_series.db'
        ensure_rating_column(db_path)  # Doit ne rien faire si la colonne existe déjà
    except Exception as e:
        pytest.fail(f"Unexpected error: {e}")

def test_rate_series():
    # Assurez-vous que la série existe dans votre base de données avant de la tester
    try:
        db_path = 'tests/test_series.db'
        rate_series('breakingbad', 8.5, db_path)
        rated_series = fetch_rated_series(db_path)
        assert 'breakingbad' in rated_series
        assert rated_series['breakingbad'] == 8.5
    except Exception as e:
        pytest.fail(f"Unexpected error: {e}")

def test_fetch_rated_series():
    db_path = 'tests/test_series.db'
    rated_series = fetch_rated_series(db_path)
    assert isinstance(rated_series, dict)
    assert len(rated_series) > 0  # Teste si des séries notées sont retournées
    for serie, note in rated_series.items():
        assert 1 <= note <= 10  # Assure que les notes sont entre 1 et 10
