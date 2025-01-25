import sys
import os
import pytest

# Ajout du répertoire 'src' au PYTHONPATH pour que Python puisse trouver les modules dans 'src/'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/search_engine')))

from key_words_functions import compute_tfidf
from key_words_functions import download_stopwords

def test_download_stopwords():
    """
    Test de téléchargement des stopwords d'une langue donnée.
    """
    stop_words = download_stopwords('english')
    assert isinstance(stop_words, list) 
    assert 'the' in stop_words #le terme "the" doit faire partie de la liste retourné

def test_compute_tfidf():
    """
    Test du calcul des scores TF-IDF et de l'extraction des termes pertinents, pour un corpus non vide et contenant plusieurs documents.
    """
    corpus = ["This is a sample document about machine learning", "This is another document about deep learning",]
    stop_words = ["this", "is", "a"]
    top_k = 2

    result = compute_tfidf(corpus, stop_words, top_k)

    # Vérifier que le résultat est un dictionnaire
    assert isinstance(result, dict)

    # Vérifier la présence des documents dans le résultat
    assert len(result) == 2

    # Vérifier l'extraction des termes pertinents (exemple à adapter)
    assert "machine" in result[0]
    assert "deep" in result[1]

def test_compute_tfidf_un_document():
    corpus = ["This is a test document"]
    stop_words = ["is", "a"]
    top_k = 3
    
    result = compute_tfidf(corpus, stop_words, top_k, max_df=1.0, min_df=1)
    
    assert len(result) == 1  
    assert 0 in result  
    assert isinstance(result[0], str)

def test_compute_tfidf_corpus_vide():
    corpus = []
    stop_words = ["is", "the", "and"]
    top_k = 5
    
    result = compute_tfidf(corpus, stop_words, top_k)
    
    assert result == {} 

def test_compute_tfidf_large_top_k():
    corpus = ["This is a test document"]
    stop_words = ["is", "a"]
    top_k = 100

    result = compute_tfidf(corpus, stop_words, top_k, max_df=1.0, min_df=1)

    assert len(result[0].split(", ")) <= 4  # Le nombre de termes ne doit pas dépasser ceux disponibles

