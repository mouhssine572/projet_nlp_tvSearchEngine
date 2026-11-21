import logging
import os
import pickle
import sqlite3
from os import PathLike
import txtai.embeddings

logger = logging.getLogger(__name__)

# Chemin de fichier accepté par sqlite3 et open()
StrPath = str | PathLike[str]
# Lignes (nom de série, texte) récupérées depuis la table 'series'
SeriesRows = list[tuple[str, str]]


# Colonnes de la table 'series' autorisées dans les requêtes SQL construites dynamiquement
ALLOWED_COLUMNS = {'serie_nom', 'serie_sub_fr', 'serie_sub_en', 'serie_kw_fr', 'serie_kw_en'}

# Fonction pour vérifier qu'un nom de colonne est autorisé avant de l'insérer dans une requête SQL
def validate_column(column: str) -> str:
    if column not in ALLOWED_COLUMNS:
        raise ValueError(f"Invalid column name: {column!r}")
    return column

# Fonction pour se connecter à une base de données SQLite
def connect_to_database(db_path: StrPath) -> sqlite3.Connection:
    return sqlite3.connect(db_path)

# Fonction pour obtenir touts les series
def print_all_series_names(db_path: StrPath) -> list[str]:
    conn = connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT serie_nom FROM series;")
        series = cursor.fetchall()
        return [serie[0] for serie in series]
    except Exception as e:
        raise Exception(f"Error fetching series names: {e}")
    finally:
        conn.close()

# Fonction pour récupérer les sous-titres et les noms des séries (subtitle_column peut etre serie_sub_fr/serie_sub_en)
def fetch_series_corpus(cursor: sqlite3.Cursor, subtitle_column: str) -> tuple[list[str], list[str]]:
    validate_column(subtitle_column)
    cursor.execute(f"SELECT serie_nom, {subtitle_column} FROM series")
    rows = cursor.fetchall()
    series_names = [row[0] for row in rows]
    corpus_all = [row[1] for row in rows]
    return series_names, corpus_all

# Fonction pour mettre à jour la base de données avec les mots-clés(keyword_column peut etre serie_kw_fr/serie_sub_en)
def update_database_with_keywords(conn: sqlite3.Connection, cursor: sqlite3.Cursor, series_names: list[str],
                                  series_top_terms: dict[int, str], keyword_column: str) -> None:
    validate_column(keyword_column)
    # Ajouter une colonne pour les mots-clés si elle n'existe pas
    try:
        cursor.execute(f"ALTER TABLE series ADD {keyword_column} TEXT;")
        logger.info("Colonne '%s' ajoutée à la table 'series'.", keyword_column)
    except sqlite3.OperationalError:
        logger.info("La colonne '%s' existe déjà.", keyword_column)
    
    # Mettre à jour la base de données avec les mots-clés
    for idx, keywords in series_top_terms.items():
        serie_name = series_names[idx]
        cursor.execute(f"""
            UPDATE series
            SET {keyword_column} = ?
            WHERE serie_nom = ?;
        """, (keywords, serie_name)) 
    conn.commit()

# Fonction pour récupérer les données des séries depuis la base de données
def fetch_series_data(cursor: sqlite3.Cursor, name_column: str, subtitle_column: str) -> SeriesRows:
    validate_column(name_column)
    validate_column(subtitle_column)
    query = f"SELECT {name_column}, {subtitle_column} FROM series;"
    cursor.execute(query)
    return cursor.fetchall()

# Fonction de pré-traitement de texte pour extraire les mots-clés
def preprocess_text(text: str) -> set[str]:
    return set(text.lower().split(', '))  # Divise la chaîne de mots-clés en un set

# Fonction pour initialiser l'instance des embeddings txtai
def initialize_embeddings() -> txtai.embeddings.Embeddings:
    embeddings = txtai.embeddings.Embeddings()
    return embeddings

# Fonction pour créer et sauvegarder les embeddings sous forme de fichier pkl
def create_and_save_embeddings(db_path: StrPath, name_column: str, subtitle_column: str,
                               pkl_path: StrPath) -> tuple[txtai.embeddings.Embeddings, SeriesRows]:
    # Initialiser les embeddings
    embeddings = initialize_embeddings()

    # Connexion à la base de données
    conn = connect_to_database(db_path)
    cursor = conn.cursor()

    rows = fetch_series_data(cursor, name_column, subtitle_column)

    # Indexer les sous-titres dans txtai
    data = [row[1] for row in rows]  # Extraction des sous-titres
    embeddings.index((i, text, None) for i, text in enumerate(data))


    # Sauvegarder les embeddings et les données dans un fichier pkl
    with open(pkl_path, 'wb') as f:
        pickle.dump({'embeddings': embeddings, 'rows': rows}, f)

    conn.close()

    return embeddings, rows

# Fonction principale pour charger ou créer les embeddings
def load_or_create_embeddings(db_path: StrPath, name_column: str, subtitle_column: str,
                              pkl_path: StrPath) -> tuple[txtai.embeddings.Embeddings, SeriesRows]:
    if os.path.exists(pkl_path):
        # Charger les embeddings à partir du fichier pkl
        with open(pkl_path, 'rb') as f:
            data = pickle.load(f)
        embeddings = data['embeddings']
        if embeddings is None:
            raise Exception("Embeddings loaded from pickle are None.")
        return embeddings, data['rows']
    else:
        return create_and_save_embeddings(db_path, name_column, subtitle_column, pkl_path)