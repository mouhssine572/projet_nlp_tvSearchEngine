from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
import sqlite3
from nltk.corpus import stopwords
import nltk

# Télécharger les stopwords français si nécessaire
nltk.download('stopwords')
french_stop_words = stopwords.words('french')


# Initialisation
corpus_all = []
series_names = []  # Pour stocker les noms des séries

# Chemin vers la base de données
bdd_path = 'D:\\xampp\\htdocs\\sae\\src\\subtitleData.db'
conn = sqlite3.connect(bdd_path)
cursor = conn.cursor()

# Récupérer les sous-titres en français pour chaque série
cursor.execute("SELECT serie_nom, serie_sub_en FROM series")
rows = cursor.fetchall()

for row in rows:
    serie_nom, corpus_serie = row
    series_names.append(serie_nom)  # Ajouter le nom de la série
    corpus_all.append(corpus_serie)  # Ajouter le corpus de la série

# Fin du chronométrage de la création du corpus
print(f"Corpus chargé avec {len(corpus_all)} séries.")

# Initialiser et ajuster le TF-IDF
vectorizer = TfidfVectorizer(stop_words=french_stop_words, max_df=0.95, min_df=1)
X = vectorizer.fit_transform(corpus_all)

# Obtenir les noms des termes (mots)
terms = vectorizer.get_feature_names_out()

# Trouver les 100 mots les plus pertinents pour chaque document
top_k = 1000  # Nombre de mots-clés à récupérer
series_top_terms = {}

for doc_idx, row in enumerate(X.toarray()):
    # Obtenir les indices triés par score décroissant
    top_indices = np.argsort(row)[::-1][:top_k]
    
    # Récupérer les mots correspondants
    top_terms = [terms[i] for i in top_indices]
    
    # Nom de la série
    serie_name = series_names[doc_idx]
    
    # Ajouter les mots-clés au dictionnaire
    series_top_terms[serie_name] = ", ".join(top_terms)  # Chaîne séparée par des virgules

# Ajouter une colonne pour les mots-clés dans la table "series"
try:
    cursor.execute("ALTER TABLE series ADD serie_kw_en TEXT;")
    print("Colonne 'serie_kw_en' ajoutée à la table 'series'.")
except sqlite3.OperationalError:
    print("La colonne 'serie_kw_en' existe déjà.")

# Mettre à jour les mots-clés pour chaque série dans la base de données
for serie_name, keywords in series_top_terms.items():
    cursor.execute("""
        UPDATE series
        SET serie_kw_en = ?
        WHERE serie_nom = ?;
    """, (keywords, serie_name))

# Enregistrer les modifications et fermer la connexion
conn.commit()
conn.close()

