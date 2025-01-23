import sys
import os
import pytest

# Ajout du répertoire 'src' au PYTHONPATH pour que Python puisse trouver les modules dans 'src/'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from search_engine.key_words_functions import compute_tfidf

# Exemple de corpus et stop words pour les tests
corpus = [
    "This is a sample document about machine learning",
    "This is another document about deep learning",
]
stop_words = ["this", "is", "a"]

top_k = 2

def test_compute_tfidf():
    """
    Test du calcul des scores TF-IDF et de l'extraction des termes pertinents.
    """
    result = compute_tfidf(corpus, stop_words, top_k)

    # Vérifier que le résultat est un dictionnaire
    assert isinstance(result, dict)

    # Vérifier la présence des documents dans le résultat
    assert len(result) == 2

    # Vérifier l'extraction des termes pertinents (exemple à adapter)
    assert "machine" in result[0]
    assert "deep" in result[1]


def test_logic():
    assert 1+1 == 2