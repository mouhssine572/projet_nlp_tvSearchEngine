from transformers import AutoTokenizer, AutoModel
from sklearn.metrics.pairwise import cosine_similarity
import torch
import sqlite3
import pandas as pd
import numpy as np
import pickle

# Connect to the SQLite database
def connect_to_db():
    db_path = '../../data/subtitleData.db'
    return sqlite3.connect(db_path)

# Load the Hugging Face model and tokenizer
model_name = "camembert-base"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)

# Function to compute embeddings
def get_embedding(text, tokenizer, model):
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
    return outputs.last_hidden_state.mean(dim=1).squeeze().numpy()

# Precompute embeddings and save to a file
def precompute_embeddings():
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT serie_nom, serie_sub_en FROM series;")
        data = cursor.fetchall()
        df = pd.DataFrame(data, columns=['serie_nom', 'serie_sub_en'])

        print("Precomputing embeddings...")
        df['embeddings'] = df['serie_sub_en'].apply(lambda x: get_embedding(x, tokenizer, model) if x else None)

        with open("precomputed_embeddings.pkl", "wb") as f:
            pickle.dump(df, f)

        print("Embeddings precomputed and saved.")
    except Exception as e:
        raise Exception(f"Error during precomputing: {e}")
    finally:
        conn.close()

def precompute_kw_embeddings():
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT serie_nom, serie_sub_en FROM series;")
        data = cursor.fetchall()
        df = pd.DataFrame(data, columns=['serie_nom', 'serie_kw_en'])

        print("Precomputing embeddings...")
        df['embeddings'] = df['serie_kw_en'].apply(lambda x: get_embedding(x, tokenizer, model) if x else None)

        with open("precomputed_kw_embeddings.pkl", "wb") as f:
            pickle.dump(df, f)

        print("Embeddings precomputed and saved.")
    except Exception as e:
        raise Exception(f"Error during precomputing: {e}")
    finally:
        conn.close()

# Recommend related series
def recommend_related_series(top_n=10):
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        # Ensure the `serie_note` column exists
        cursor.execute("PRAGMA table_info(series);")
        columns = [col[1] for col in cursor.fetchall()]
        if 'serie_note' not in columns:
            return "aucun series noter"

        # Load precomputed embeddings
        with open("precomputed_embeddings.pkl", "rb") as f:
            df = pickle.load(f)

        # Fetch ratings data
        cursor.execute("SELECT serie_nom, serie_note FROM series;")
        ratings_data = cursor.fetchall()
        ratings_df = pd.DataFrame(ratings_data, columns=['serie_nom', 'serie_note'])

        # Merge and process data
        df = pd.merge(df, ratings_df, on='serie_nom', how='left')
        df['serie_note'] = df['serie_note'].fillna(5.0)

        global_recommendations = []
        for i, row_i in df.iterrows():
            for j, row_j in df.iterrows():
                if i != j and row_i['embeddings'] is not None and row_j['embeddings'] is not None:
                    similarity = cosine_similarity([row_i['embeddings']], [row_j['embeddings']])[0][0]
                    score = similarity * (row_i['serie_note'] / 10)
                    global_recommendations.append((row_j['serie_nom'], score))

        # Remove duplicates and return top recommendations
        global_recommendations = sorted(global_recommendations, key=lambda x: x[1], reverse=True)
        unique_recommendations = []
        seen = set()
        for name, score in global_recommendations:
            if name not in seen:
                unique_recommendations.append((name, score))
                seen.add(name)

        return unique_recommendations[:top_n]

    except Exception as e:
        raise Exception(f"Error during recommendation: {e}")
    finally:
        conn.close()