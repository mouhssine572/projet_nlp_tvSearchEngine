import sys
import os
import pytest
import txtai

# Ajout du répertoire 'src' au PYTHONPATH pour que Python puisse trouver les modules dans 'src/'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/search_engine')))

from search_engine_functions import preprocess_text
from search_engine_functions import initialize_embeddings
from search_engine_functions import index_subtitles


def test_preprocess_text_basic():
    text = "keyword1, keyword2, keyword3"
    result = preprocess_text(text)
    assert result == {"keyword1", "keyword2", "keyword3"}

def test_preprocess_text_vide():
    text = ""
    result = preprocess_text(text)
    assert result == {''}  # Doit retourner un ensemble vide

def test_initialize_embeddings():
    embeddings = initialize_embeddings()
    assert isinstance(embeddings, txtai.embeddings.Embeddings)  # Vérifie que l'objet est de type txtai

def test_index_subtitles():
    embeddings = initialize_embeddings()
    rows = [(0, "This is the first subtitle."), (1, "This is the second subtitle.")]
    
    index_subtitles(embeddings, rows)
    
    results = embeddings.search("subtitle", 10)
    assert len(results) == len(rows)  # On vérifie que deux sous-titres sont bien indexés

def test_index_subtitles_vides():
    embeddings = initialize_embeddings()
    rows = []
    index_subtitles(embeddings, rows)
    results = embeddings.search(" ", 10)
    assert len(results) == 0  # L'index ne doit contenir aucun élément


