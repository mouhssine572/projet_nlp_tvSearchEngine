import os

import pytest

from src.recom_engine.prog_recom import recommend_related_series
from src.recom_engine.series_rating import rate_series


def recommend(db_path, indexes, user_id, top_n=5, **kwargs):
    embeddings, rows = indexes["en"]
    return recommend_related_series(
        db_path, "serie_nom", "serie_kw_en", "unused", top_n, embeddings, rows, user_id=user_id, **kwargs
    )


def test_recommend_related_series(db_copy, keyword_indexes):
    """
    Teste la fonction de recommandation pour s'assurer qu'elle retourne une liste avec les séries recommandées.
    """
    recommendations = recommend(db_copy, keyword_indexes, "alice")

    assert isinstance(recommendations, list), "Les recommandations doivent être une liste."
    assert 0 < len(recommendations) <= 5, "Les recommandations doivent contenir entre 1 et top_n éléments."
    for rec in recommendations:
        assert isinstance(rec, tuple) and len(rec) == 2
        assert isinstance(rec[0], str), "Le nom de la série doit être une chaîne de caractères."
        assert isinstance(rec[1], float), "Le score de la recommandation doit être un nombre flottant."


def test_recommend_related_series_sans_doublons_et_triees(db_copy, keyword_indexes):
    rate_series("dexter", 9, db_copy, "alice")
    recommendations = recommend(db_copy, keyword_indexes, "alice")

    noms = [nom for nom, _ in recommendations]
    scores = [score for _, score in recommendations]
    assert len(noms) == len(set(noms)), "Une série ne doit apparaître qu'une seule fois."
    assert scores == sorted(scores, reverse=True), "Les recommandations doivent être triées par score décroissant."


def test_recommend_related_series_cree_l_index(tmp_path, db_copy):
    index_path = str(tmp_path / "embeddings_test")
    recommendations = recommend_related_series(
        db_copy, "serie_nom", "serie_kw_en", index_path, top_n=5, user_id="alice"
    )
    assert os.path.exists(index_path), "Le dossier d'embeddings doit être créé au premier appel."
    assert len(recommendations) > 0


# --- Recommandations personnalisées ---


def test_series_notees_exclues(db_copy, keyword_indexes):
    for serie, note in [("dexter", 9), ("lost", 3), ("friends", 8)]:
        rate_series(serie, note, db_copy, "alice")
    noms = [nom for nom, _ in recommend(db_copy, keyword_indexes, "alice", top_n=10)]
    assert not {"dexter", "lost", "friends"} & set(noms)
    assert len(noms) == 7  # Toutes les autres séries de la base de test


def test_basees_sur_les_series_bien_notees(db_copy, keyword_indexes):
    embeddings, rows = keyword_indexes["en"]
    names = [name for name, _ in rows]
    dexter = names.index("dexter")
    # Série la plus proche de dexter d'après l'index
    closest = next(rows[uid][0] for uid, _ in embeddings.search(rows[dexter][1], len(rows)) if uid != dexter)

    rate_series("dexter", 10, db_copy, "alice")
    assert recommend(db_copy, keyword_indexes, "alice", top_n=1)[0][0] == closest


def test_notes_basses_ignorees(db_copy, keyword_indexes):
    # Une note inférieure au seuil ne sert pas de base : même résultat que sans note, sauf la série notée
    rate_series("dexter", 2, db_copy, "alice")
    sans_notes = [nom for nom, _ in recommend(db_copy, keyword_indexes, "bob", top_n=10) if nom != "dexter"]
    avec_note_basse = [nom for nom, _ in recommend(db_copy, keyword_indexes, "alice", top_n=10)]
    assert avec_note_basse == sans_notes


def test_recommandations_par_utilisateur(db_copy, keyword_indexes):
    rate_series("thevampirediaries", 10, db_copy, "alice")
    rate_series("thesopranos", 10, db_copy, "bob")
    alice = [nom for nom, _ in recommend(db_copy, keyword_indexes, "alice")]
    bob = [nom for nom, _ in recommend(db_copy, keyword_indexes, "bob")]
    assert "thevampirediaries" not in alice and "thesopranos" not in bob
    assert "thevampirediaries" in bob or alice != bob


@pytest.mark.parametrize("min_rating", [5, 9])
def test_seuil_min_rating(db_copy, keyword_indexes, min_rating):
    rate_series("dexter", 8, db_copy, "alice")
    sans_notes = [nom for nom, _ in recommend(db_copy, keyword_indexes, "bob", top_n=10)]
    noms = [nom for nom, _ in recommend(db_copy, keyword_indexes, "alice", top_n=3, min_rating=min_rating)]
    assert "dexter" not in noms
    if min_rating == 9:  # dexter (8) n'est pas une série appréciée : recommandations génériques
        assert noms == [nom for nom in sans_notes if nom != "dexter"][:3]
