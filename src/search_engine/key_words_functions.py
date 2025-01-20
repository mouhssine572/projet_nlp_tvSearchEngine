from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
import sqlite3
from nltk.corpus import stopwords
import nltk
import utile 


# Fonction pour télécharger les stopwords
def download_stopwords(language):
    nltk.download('stopwords')
    return stopwords.words(language)

# Function to connect to the database
def connect_to_database(db_path):
    return sqlite3.connect(db_path)

# Fonction pour récupérer les sous-titres et les noms des séries (subtitle_column peut etre serie_sub_fr/serie_sub_en)
def fetch_series_data(cursor, subtitle_column):
    cursor.execute(f"SELECT serie_nom, {subtitle_column} FROM series")
    rows = cursor.fetchall()
    series_names = [row[0] for row in rows]
    corpus_all = [row[1] for row in rows]
    return series_names, corpus_all

# Fonction pour calculer les scores TF-IDF et récupérer les termes pertinents
def compute_tfidf(corpus, stop_words, top_k=1000, max_df=0.95, min_df=1):
    vectorizer = TfidfVectorizer(stop_words=stop_words, max_df=max_df, min_df=min_df)
    X = vectorizer.fit_transform(corpus)
    terms = vectorizer.get_feature_names_out()
    
    # Obtenir les termes les plus pertinents pour chaque document
    series_top_terms = {}
    for doc_idx, row in enumerate(X.toarray()):
        top_indices = np.argsort(row)[::-1][:top_k]
        top_terms = [terms[i] for i in top_indices]
        series_top_terms[doc_idx] = ", ".join(top_terms)
    return series_top_terms

# Fonction pour mettre à jour la base de données avec les mots-clés(keyword_column peut etre serie_kw_fr/serie_sub_en)
def update_database_with_keywords(conn, cursor, series_names, series_top_terms, keyword_column):
    # Ajouter une colonne pour les mots-clés si elle n'existe pas
    try:
        cursor.execute(f"ALTER TABLE series ADD {keyword_column} TEXT;")
        print(f"Colonne '{keyword_column}' ajoutée à la table 'series'.")
    except sqlite3.OperationalError:
        print(f"La colonne '{keyword_column}' existe déjà.")
    
    # Mettre à jour la base de données avec les mots-clés
    for idx, keywords in series_top_terms.items():
        serie_name = series_names[idx]
        cursor.execute(f"""
            UPDATE series
            SET {keyword_column} = ?
            WHERE serie_nom = ?;
        """, (keywords, serie_name))
    
    conn.commit()

# Fonction principale pour exécuter tout le processus
def process_subtitles_to_keywords(db_path, stop_words, subtitle_column='serie_sub_fr', keyword_column='serie_kw_fr', top_k=1000):
    conn = connect_to_database(db_path)
    cursor = conn.cursor()
    
    # Récupérer les données
    series_names, corpus_all = fetch_series_data(cursor, subtitle_column)
    print(f"Corpus chargé avec {len(corpus_all)} séries.")
    
    # Calculer les scores TF-IDF et extraire les mots-clés
    series_top_terms = compute_tfidf(corpus_all, stop_words, top_k)
    
    # Mettre à jour la base de données avec les mots-clés
    update_database_with_keywords(conn, cursor, series_names, series_top_terms, keyword_column)
    
    # Fermer la connexion
    conn.close()


