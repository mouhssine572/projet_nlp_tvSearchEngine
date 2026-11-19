import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/recom_engine')))

from prog_recom import recommend_related_series

DB_PATH = os.path.join(os.path.dirname(__file__), 'test_series.db')


def test_recommend_related_series(tmp_path):
    """
    Teste la fonction de recommandation pour s'assurer qu'elle retourne une liste avec les séries recommandées.
    """
    pkl_path = str(tmp_path / "embeddings_test.pkl")
    recommendations = recommend_related_series(DB_PATH, 'serie_nom', 'serie_kw_en', pkl_path, top_n=5)

    # Vérifier que la fonction retourne une liste de recommandations
    assert isinstance(recommendations, list), "Les recommandations doivent être une liste."
    assert 0 < len(recommendations) <= 5, "Les recommandations doivent contenir entre 1 et top_n éléments."

    # Vérifier que les recommandations contiennent des tuples (nom de la série, score)
    for rec in recommendations:
        assert isinstance(rec, tuple), "Chaque recommandation doit être un tuple."
        assert len(rec) == 2, "Chaque tuple de recommandation doit avoir deux éléments."
        assert isinstance(rec[0], str), "Le nom de la série doit être une chaîne de caractères."
        assert isinstance(rec[1], float), "Le score de la recommandation doit être un nombre flottant."

def test_recommend_related_series_sans_doublons_et_triees(tmp_path):
    pkl_path = str(tmp_path / "embeddings_test.pkl")
    recommendations = recommend_related_series(DB_PATH, 'serie_nom', 'serie_kw_en', pkl_path, top_n=5)

    noms = [nom for nom, _ in recommendations]
    scores = [score for _, score in recommendations]
    assert len(noms) == len(set(noms)), "Une série ne doit apparaître qu'une seule fois."
    assert scores == sorted(scores, reverse=True), "Les recommandations doivent être triées par score décroissant."

def test_recommend_related_series_reutilise_le_pkl(tmp_path):
    pkl_path = str(tmp_path / "embeddings_test.pkl")
    recommend_related_series(DB_PATH, 'serie_nom', 'serie_kw_en', pkl_path, top_n=5)
    assert os.path.exists(pkl_path), "Le fichier d'embeddings doit être créé au premier appel."

    recommendations = recommend_related_series(DB_PATH, 'serie_nom', 'serie_kw_en', pkl_path, top_n=5)
    assert len(recommendations) > 0
