import sys
import os
import pytest
import txtai

# Ajout du répertoire 'src' au PYTHONPATH pour que Python puisse trouver les modules dans 'src/'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from utile import preprocess_text
from utile import initialize_embeddings
from utile import create_and_save_embeddings
from utile import load_or_create_embeddings

DB_PATH = os.path.join(os.path.dirname(__file__), 'test_series.db')


def test_preprocess_text_basic():
    text = "keyword1, keyword2, keyword3"
    result = preprocess_text(text)
    assert result == {"keyword1", "keyword2", "keyword3"}

def test_preprocess_text_vide():
    text = ""
    result = preprocess_text(text)
    assert result == {''}

def test_initialize_embeddings():
    embeddings = initialize_embeddings()
    assert isinstance(embeddings, txtai.embeddings.Embeddings)  # Vérifie que l'objet est de type txtai

def test_create_and_save_embeddings(tmp_path):
    pkl_path = tmp_path / "embeddings_test.pkl"

    embeddings, rows = create_and_save_embeddings(DB_PATH, 'serie_nom', 'serie_kw_en', str(pkl_path))

    assert pkl_path.exists()  # Le fichier pkl doit être créé
    assert len(rows) > 0
    results = embeddings.search("test", len(rows))
    assert len(results) == len(rows)  # Toutes les séries doivent être indexées

def test_load_or_create_embeddings_charge_le_pkl(tmp_path):
    pkl_path = str(tmp_path / "embeddings_test.pkl")
    _, rows_crees = create_and_save_embeddings(DB_PATH, 'serie_nom', 'serie_kw_en', pkl_path)

    embeddings, rows_charges = load_or_create_embeddings(DB_PATH, 'serie_nom', 'serie_kw_en', pkl_path)

    assert embeddings is not None
    assert rows_charges == rows_crees  # Les données chargées doivent être identiques à celles sauvegardées
