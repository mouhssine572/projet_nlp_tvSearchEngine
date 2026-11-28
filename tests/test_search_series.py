import os

from src.search_engine.search_engine_functions import search_series

DB_PATH = os.path.join(os.path.dirname(__file__), "test_series.db")

ROWS = [
    ("dexter", "dexter, tueur, miami, police"),
    ("thevampirediaries", "vampire, elena, stefan, sang"),
    ("friends", "ross, rachel, café"),
]


class FakeEmbeddings:
    """Remplace txtai : renvoie toutes les séries avec un score fixe et garde la dernière requête reçue."""

    def __init__(self, scores):
        self.scores = scores
        self.last_query = None

    def count(self):
        return len(self.scores)

    def search(self, query, limit):
        self.last_query = query
        return list(enumerate(self.scores))[:limit]


def run_search(query, scores=(0.5, 0.5, 0.5), **kwargs):
    embeddings = FakeEmbeddings(scores)
    results = search_series(query, DB_PATH, "serie_nom", "serie_kw_fr", "unused", embeddings, ROWS, **kwargs)
    return results, embeddings


def test_search_series_bonus_et_mots_cles():
    results, _ = run_search("Le VAMPIRE, sang", lang="fr")
    assert results[0].serie == "thevampirediaries"
    assert results[0].keywords == ["sang", "vampire"]
    assert results[0].score == 0.5 + 2 * 0.3


def test_search_series_mots_cles_sans_accents():
    results, _ = run_search("cafe", lang="fr")
    assert results[0].serie == "friends"
    assert results[0].keywords == ["café"]


def test_search_series_mots_vides_retires_de_la_requete():
    _, embeddings = run_search("le tueur de miami", lang="fr")
    assert embeddings.last_query == "tueur miami"


def test_search_series_top_n():
    results, _ = run_search("tueur", lang="fr", top_n=2)
    assert len(results) == 2


def test_search_series_bonus_parametrable():
    results, _ = run_search("tueur", lang="fr", keyword_bonus=1)
    assert results[0].serie == "dexter"
    assert results[0].score == 1.5


def test_search_series_sans_bonus():
    results, _ = run_search("tueur", scores=(0.2, 0.9, 0.1), lang="fr", keyword_bonus=0)
    assert results[0].serie == "thevampirediaries"


def test_search_series_extrait_de_sous_titres():
    results, _ = run_search("miami", lang="fr", top_n=1, excerpt_column="serie_sub_fr")
    assert results[0].serie == "dexter"
    assert "miami" in results[0].excerpt.lower()


def test_search_series_sans_extrait_par_defaut():
    results, _ = run_search("miami", lang="fr")
    assert all(result.excerpt is None for result in results)


class FakeExcerptEmbeddings(FakeEmbeddings):
    """Index d'extraits : plusieurs entrées par série, identifiées par '<série>:<extrait>'."""

    def search(self, query, limit):
        self.last_query = query
        return self.scores[:limit]

    def count(self):
        return len(self.scores)


def test_search_series_index_d_extraits_garde_le_meilleur_score():
    embeddings = FakeExcerptEmbeddings([("1:0", 0.9), ("0:3", 0.6), ("1:4", 0.2), ("0:1", 0.1)])
    results = search_series(
        "x", DB_PATH, "serie_nom", "serie_kw_fr", "unused", embeddings, ROWS, lang="fr", keyword_bonus=0
    )
    assert [(result.serie, result.score) for result in results] == [("thevampirediaries", 0.9), ("dexter", 0.6)]


def test_search_series_mots_cles_lemmatises():
    # "vampires" (pluriel) correspond au mot-clé "vampire" grâce à la lemmatisation
    results, _ = run_search("vampires", lang="fr")
    assert results[0].serie == "thevampirediaries"
    assert results[0].keywords == ["vampire"]


def test_search_series_embeddings_absents():
    import pytest

    with pytest.raises(RuntimeError):
        search_series("x", DB_PATH, "serie_nom", "serie_kw_fr", "unused", object(), ROWS)
