import os
import sqlite3

import pytest
from pydantic import ValidationError

from src.API.web_services import RateSeriesRequest, SearchRequest
from src.recom_engine.series_rating import rate_series
from src.utile import fetch_series_corpus, fetch_series_data, validate_column

DB_PATH = os.path.join(os.path.dirname(__file__), "test_series.db")


# --- Recherche ---


def test_search_request_valide():
    request = SearchRequest(query="crime drug", lang="en")
    assert request.lang == "en"


@pytest.mark.parametrize("lang", ["de", "", "FR", None])
def test_search_request_langue_invalide(lang):
    with pytest.raises(ValidationError):
        SearchRequest(query="crime drug", lang=lang)


def test_search_request_sans_requete():
    with pytest.raises(ValidationError):
        SearchRequest(lang="fr")


# --- Notation ---


@pytest.mark.parametrize("rating", [1, 5, 10])
def test_rate_request_note_valide(rating):
    request = RateSeriesRequest(user_id="alice", serie_name="breakingbad", rating=rating)
    assert request.rating == rating


@pytest.mark.parametrize("rating", [0, 11, -3, "abc", None])
def test_rate_request_note_invalide(rating):
    with pytest.raises(ValidationError):
        RateSeriesRequest(user_id="alice", serie_name="breakingbad", rating=rating)


@pytest.mark.parametrize("rating", [0, 10.5, -1])
def test_rate_series_note_hors_plage(rating, db_copy):
    with pytest.raises(ValueError):
        rate_series("breakingbad", rating, db_copy, "alice")


def test_rate_series_serie_inconnue(db_copy):
    with pytest.raises(LookupError, match="not found"):
        rate_series("serie_qui_nexiste_pas", 7, db_copy, "alice")


@pytest.mark.parametrize("user_id", ["", "a b", "x" * 51, "alice;--", "élodie"])
def test_rate_request_utilisateur_invalide(user_id):
    with pytest.raises(ValidationError):
        RateSeriesRequest(user_id=user_id, serie_name="breakingbad", rating=5)


def test_rate_request_sans_utilisateur():
    with pytest.raises(ValidationError):
        RateSeriesRequest(serie_name="breakingbad", rating=5)


# --- Noms de colonnes SQL ---


def test_validate_column_valide():
    assert validate_column("serie_kw_en") == "serie_kw_en"


@pytest.mark.parametrize("column", ["serie_note; DROP TABLE series", "inconnue", ""])
def test_validate_column_invalide(column):
    with pytest.raises(ValueError):
        validate_column(column)


def test_fetch_series_data_colonne_invalide():
    conn = sqlite3.connect(DB_PATH)
    try:
        with pytest.raises(ValueError):
            fetch_series_data(conn.cursor(), "serie_nom", "serie_kw_en FROM series; --")
    finally:
        conn.close()


def test_fetch_series_corpus_colonne_invalide():
    conn = sqlite3.connect(DB_PATH)
    try:
        with pytest.raises(ValueError):
            fetch_series_corpus(conn.cursor(), "colonne_inexistante")
    finally:
        conn.close()


def test_search_request_langue_auto_par_defaut():
    request = SearchRequest(query="crime drug")
    assert request.lang == "auto"


@pytest.mark.parametrize("top_n", [0, 21, -1])
def test_search_request_top_n_invalide(top_n):
    with pytest.raises(ValidationError):
        SearchRequest(query="crime drug", top_n=top_n)


@pytest.mark.parametrize("keyword_bonus", [-0.1, 1.5])
def test_search_request_bonus_invalide(keyword_bonus):
    with pytest.raises(ValidationError):
        SearchRequest(query="crime drug", keyword_bonus=keyword_bonus)
