import sqlite3

from src.metadata.tmdb import (
    ensure_metadata_columns,
    fetch_metadata,
    load_titles,
    parse_tv_result,
    search_tv,
    update_metadata,
)
from src.search_engine.search_engine_functions import search_series
from src.utile import print_all_series_names

GENRES = {18: "Drame", 80: "Crime", 35: "Comédie"}


class FakeTMDB:
    """Remplace l'API de TMDB : renvoie des réponses fixes et garde les appels reçus."""

    def __init__(self, results):
        self.results = results  # titre -> liste de résultats
        self.calls = []

    def __call__(self, path, params):
        self.calls.append((path, params))
        if path == "/genre/tv/list":
            return {"genres": [{"id": i, "name": name} for i, name in GENRES.items()]}
        results = self.results.get(params["query"], [])
        if "first_air_date_year" in params:
            results = [r for r in results if r["first_air_date"].startswith(params["first_air_date_year"])]
        return {"results": results}


def test_parse_tv_result():
    result = {"name": "Breaking Bad", "first_air_date": "2008-01-20", "genre_ids": [18, 80, 999]}
    assert parse_tv_result(result, GENRES) == (2008, "Drame, Crime")


def test_parse_tv_result_sans_date_ni_genre():
    assert parse_tv_result({"first_air_date": "", "genre_ids": []}, GENRES) == (None, None)


def test_search_tv_filtre_par_annee():
    fetch = FakeTMDB({"V": [{"first_air_date": "1984-10-26"}, {"first_air_date": "2009-11-03"}]})
    assert search_tv(fetch, "V", 2009)["first_air_date"] == "2009-11-03"


def test_search_tv_sans_resultat_pour_l_annee():
    fetch = FakeTMDB({"Lost": [{"first_air_date": "2004-09-22"}]})
    assert search_tv(fetch, "Lost", 1990)["first_air_date"] == "2004-09-22"
    assert search_tv(fetch, "Inconnue") is None


def test_titles_couvre_les_series_de_test():
    titles = load_titles()
    assert set(print_all_series_names("tests/test_series.db")) <= set(titles)
    assert titles["breakingbad"] == {"title": "Breaking Bad", "year": 2008}


def test_ensure_metadata_columns(db_copy):
    ensure_metadata_columns(db_copy)
    ensure_metadata_columns(db_copy)  # Idempotent
    conn = sqlite3.connect(db_copy)
    columns = {col[1] for col in conn.execute("PRAGMA table_info(series);")}
    conn.close()
    assert {"serie_annee", "serie_genre"} <= columns


def test_fetch_metadata_sans_colonnes(db_copy):
    assert fetch_metadata(db_copy, ["dexter"]) == {}


def test_update_metadata(db_copy):
    fetch = FakeTMDB(
        {
            "Breaking Bad": [{"name": "Breaking Bad", "first_air_date": "2008-01-20", "genre_ids": [18, 80]}],
            "Friends": [{"name": "Friends", "first_air_date": "1994-09-22", "genre_ids": [35]}],
        }
    )
    titles = {"breakingbad": {"title": "Breaking Bad", "year": 2008}, "friends": {"title": "Friends"}}
    assert update_metadata(db_copy, fetch, titles) == 2  # Les autres séries n'ont pas de résultat
    assert fetch_metadata(db_copy, ["breakingbad", "friends", "dexter"]) == {
        "breakingbad": (2008, "Drame, Crime"),
        "friends": (1994, "Comédie"),
        "dexter": (None, None),
    }

    # Deuxième passage : seules les séries sans année sont recherchées
    fetch.calls.clear()
    update_metadata(db_copy, fetch, titles)
    queries = {params.get("query") for _, params in fetch.calls}
    assert "Breaking Bad" not in queries and "Friends" not in queries


def test_metadata_dans_les_resultats_de_recherche(db_copy, keyword_indexes):
    ensure_metadata_columns(db_copy)
    conn = sqlite3.connect(db_copy)
    conn.execute("UPDATE series SET serie_annee = 2008, serie_genre = 'Drame, Crime' WHERE serie_nom = 'breakingbad'")
    conn.commit()
    conn.close()

    embeddings, rows = keyword_indexes["en"]
    results = search_series(
        "drug", db_copy, "serie_nom", "serie_kw_en", "unused", embeddings, rows, lang="en", top_n=10
    )
    by_name = {result.serie: result for result in results}
    assert (by_name["breakingbad"].year, by_name["breakingbad"].genre) == (2008, "Drame, Crime")
    assert (by_name["dexter"].year, by_name["dexter"].genre) == (None, None)
