#!/usr/bin/env python
# coding: utf-8

# In[2]:


from transformers import AutoTokenizer, AutoModel
from sklearn.metrics.pairwise import cosine_similarity
import torch
import sqlite3
import pandas as pd
import numpy as np
import pickle


# In[25]:


# Step 1: Connect to SQLite Database
db_path = 'D:\\xampp\\htdocs\\sae\\src\\subtitleData.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()


# In[4]:


# Step 2: Load Pre-trained Hugging Face Model
model_name = "camembert-base"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name)


# In[5]:


# Function to Compute BERT Embedding
def get_embedding(text, tokenizer, model):
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
    return outputs.last_hidden_state.mean(dim=1).squeeze().numpy()  # Mean over tokens


# In[6]:


# Function to Precompute and Store Embeddings
def precompute_embeddings():
    try:
        # Fetch series and subtitles
        cursor.execute("SELECT serie_nom, serie_sub_en FROM series;")
        data = cursor.fetchall()
        df = pd.DataFrame(data, columns=['serie_nom', 'serie_sub_en'])

        # Generate embeddings and store them
        print("Precomputing embeddings...")
        df['embeddings'] = df['serie_sub_en'].apply(lambda x: get_embedding(x, tokenizer, model) if x else None)

        # Save precomputed embeddings to a file
        with open("precomputed_embeddings.pkl", "wb") as f:
            pickle.dump(df, f)

        print("Embeddings precomputed and saved.")
    except Exception as e:
        print(f"An error occurred during precomputing: {e}")


# In[38]:


def recommend_related_series(top_n=10):
    try:
        # Load precomputed embeddings
        with open("precomputed_embeddings.pkl", "rb") as f:
            df = pickle.load(f)

        # Fetch ratings from the database
        cursor.execute("SELECT serie_nom, serie_note FROM series;")
        ratings_data = cursor.fetchall()
        ratings_df = pd.DataFrame(ratings_data, columns=['serie_nom', 'serie_note'])

        # Merge ratings with embeddings
        df = pd.merge(df, ratings_df, on='serie_nom', how='left')

        # Assign default rating of 5 for series with missing ratings
        df['serie_note'] = df['serie_note'].fillna(5.0)

        # Fetch rated series to exclude them
        rated_series = fetch_rated_series()

        # Aggregate similarities for a single global recommendation list
        global_recommendations = []
        for i, row_i in df.iterrows():
            if row_i['serie_note'] > 5.0:  # Include only rated series for comparison
                for j, row_j in df.iterrows():
                    if i != j and row_i['embeddings'] is not None and row_j['embeddings'] is not None:
                        similarity = cosine_similarity([row_i['embeddings']], [row_j['embeddings']])[0][0]
                        rating_j = row_j['serie_note']
                        refined_similarity = similarity * (row_i['serie_note'] / 10) * (rating_j / 10)  # Weighted similarity
                        global_recommendations.append((row_j['serie_nom'], refined_similarity))

        # Sort by similarity score in descending order
        global_recommendations = sorted(global_recommendations, key=lambda x: x[1], reverse=True)

        # Filter out rated series
        global_recommendations = [(name, score) for name, score in global_recommendations if name not in rated_series]

        # Remove duplicates while maintaining order
        seen = set()
        unique_recommendations = []
        for name, score in global_recommendations:
            if name not in seen:
                unique_recommendations.append((name, score))
                seen.add(name)

        # Select top N recommendations
        unique_recommendations = unique_recommendations[:top_n]

        # Extract series names into a list
        recommended_series = [name for name, _ in unique_recommendations]

        # Display global recommendations
        #print(f"Top {top_n} global recommendations excluding rated series:")
        #for serie_name, score in unique_recommendations:
            #print(f"  Serie: {serie_name}, Weighted Similarity Score: {score:.2f}")

        # Return the list of recommended series
        return recommended_series

    except Exception as e:
        print(f"An error occurred: {e}")
        return []



# In[37]:


def fetch_rated_series():
    """
    Fetches all series with non-empty ratings from the database.
    """
    try:
        cursor.execute("SELECT serie_nom, serie_note FROM series WHERE serie_note IS NOT NULL;")
        rated_series = cursor.fetchall()
        #print("Rated Series:")
        #for serie, note in rated_series:
            #print(f"Serie: {serie}, Rating: {note}")
        return set([serie for serie, _ in rated_series])
    except Exception as e:
        print(f"An error occurred while fetching rated series: {e}")
        return set()


# In[9]:


# Precompute embeddings (one-time operation)
#precompute_embeddings()


# In[39]:


fetch_rated_series()


# In[42]:


recommend_related_series(top_n=10)


# In[23]:


list_recommendation = recommend_related_series(top_n=10)
# Close the database connection
conn.close()


# In[13]:


list_recommendation

