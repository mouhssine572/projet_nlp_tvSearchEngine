import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/recom_engine')))

from transformers import AutoTokenizer, AutoModel
import numpy as np
import pickle
import pandas as pd

from prog_recom import recommend_related_series
from prog_recom import get_embedding
from prog_recom import precompute_embeddings


def test_get_embedding():
    """
    Teste la fonction 'get_embedding' pour s'assurer qu'elle renvoie des embeddings de taille correcte.
    """
    model_name = "camembert-base"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name)

    text = "This is a test sentence."
    embedding = get_embedding(text, tokenizer, model)
    
    # Vérifier que l'embedding est un tableau numpy
    assert isinstance(embedding, np.ndarray), "L'embedding doit être un tableau numpy."
    
    # Vérifier que l'embedding a une dimension correcte (ex: 768 pour Camembert)
    assert embedding.shape == (768,), f"L'embedding doit avoir la forme (768,), mais il a la forme {embedding.shape}."

def test_precompute_embeddings():
    # Vérifiez si le fichier existe déjà et le supprimez pour un test propre
    output_file = "tests/precomputed_embeddings_test.pkl"
    if os.path.exists(output_file):
        os.remove(output_file)
    
    # Appelez la fonction de pré-calcul des embeddings
    try:
        db_path = 'tests/test_series.db'
        precompute_embeddings(db_path, output_file)
    except Exception as e:
        pytest.fail(f"Exception raised during precomputing embeddings: {e}")
    
    # Vérifiez si le fichier a été créé
    assert os.path.exists(output_file), "The file precomputed_embeddings_test.pkl was not created."

    # Vérifiez si le fichier contient des données valides
    with open(output_file, "rb") as f:
        data = pickle.load(f)
        assert not data.empty, "The precomputed embeddings file is empty."
        assert "embeddings" in data.columns, "The embeddings column is missing in the saved data."

def test_recommend_related_series():
    """
    Teste la fonction de recommandation pour s'assurer qu'elle retourne une liste avec les séries recommandées.
    """
    # Appeler la fonction recommend_related_series
    db_path = 'tests/test_series.db'
    embeddings_path = 'tests/precomputed_embeddings_test.pkl'
    recommendations = recommend_related_series(db_path, embeddings_path, top_n=5)

    # Vérifier que la fonction retourne une liste de recommandations
    assert isinstance(recommendations, list), "Les recommandations doivent être une liste."
    assert len(recommendations) > 0, "Les recommandations ne doivent pas être vides."

    # Vérifier que les recommandations contiennent des tuples (nom de la série, score)
    for rec in recommendations:
        assert isinstance(rec, tuple), "Chaque recommandation doit être un tuple."
        assert len(rec) == 2, "Chaque tuple de recommandation doit avoir deux éléments."
        assert isinstance(rec[0], str), "Le nom de la série doit être une chaîne de caractères."
        assert isinstance(rec[1], float), "Le score de la recommandation doit être un nombre flottant."

    recommendations_df = pd.DataFrame(recommendations, columns=['Serie Name', 'Score'])
    print("\nTop Recommendations:")
    print(recommendations_df)

