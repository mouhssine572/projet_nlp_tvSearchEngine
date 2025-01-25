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

# Fonction pour calculer les scores TF-IDF et récupérer les termes pertinents
def compute_tfidf(corpus, stop_words, top_k, max_df=0.95, min_df=1):

    # Cas ou le corpus est vide
    if not corpus:
        return {}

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

# Fonction principale pour exécuter tout le processus
def process_subtitles_to_keywords(db_path, stop_words, subtitle_column='serie_sub_fr', keyword_column='serie_kw_fr', top_k=1000):
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    
    # Récupérer les données
    series_names, corpus_all = utile.fetch_series_corpus(cursor, subtitle_column)
    print(f"Corpus chargé avec {len(corpus_all)} séries.")
    
    # Calculer les scores TF-IDF et extraire les mots-clés
    series_top_terms = compute_tfidf(corpus_all, stop_words, top_k)
    
    # Mettre à jour la base de données avec les mots-clés
    utile.update_database_with_keywords(conn, cursor, series_names, series_top_terms, keyword_column)
    
    # Fermer la connexion
    conn.close()


