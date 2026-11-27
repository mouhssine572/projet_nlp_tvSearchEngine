import os

import txtai

from src.utile import create_and_save_embeddings, initialize_embeddings, load_or_create_embeddings, preprocess_text

DB_PATH = os.path.join(os.path.dirname(__file__), "test_series.db")


def test_preprocess_text_basic():
    text = "keyword1, keyword2, keyword3"
    result = preprocess_text(text)
    assert result == {"keyword1", "keyword2", "keyword3"}


def test_preprocess_text_vide():
    text = ""
    result = preprocess_text(text)
    assert result == {""}


def test_initialize_embeddings():
    embeddings = initialize_embeddings()
    assert isinstance(embeddings, txtai.embeddings.Embeddings)  # Vérifie que l'objet est de type txtai


def test_create_and_save_embeddings(tmp_path):
    index_path = tmp_path / "embeddings_test"

    embeddings, rows = create_and_save_embeddings(DB_PATH, "serie_nom", "serie_kw_en", str(index_path))

    assert index_path.exists()  # Le dossier de l'index doit être créé
    assert len(rows) > 0
    results = embeddings.search("test", len(rows))
    assert len(results) == len(rows)  # Toutes les séries doivent être indexées


def test_load_or_create_embeddings_recharge_l_index(tmp_path):
    index_path = str(tmp_path / "embeddings_test")
    _, rows_crees = create_and_save_embeddings(DB_PATH, "serie_nom", "serie_kw_en", index_path)

    embeddings, rows_charges = load_or_create_embeddings(DB_PATH, "serie_nom", "serie_kw_en", index_path)

    assert embeddings is not None
    assert rows_charges == rows_crees  # Les données chargées doivent être identiques à celles sauvegardées
