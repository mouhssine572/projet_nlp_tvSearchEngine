import json
import logging
import sqlite3
from os import PathLike
from pathlib import Path

import txtai.embeddings

logger = logging.getLogger(__name__)

# Chemin de fichier accepté par sqlite3 et open()
StrPath = str | PathLike[str]
# Lignes (nom de série, texte) récupérées depuis la table 'series'
SeriesRows = list[tuple[str, str]]
# Fichier, dans le dossier de l'index, qui contient les lignes associées aux embeddings
ROWS_FILENAME = "rows.json"


# Colonnes de la table 'series' autorisées dans les requêtes SQL construites dynamiquement
ALLOWED_COLUMNS = {"serie_nom", "serie_sub_fr", "serie_sub_en", "serie_kw_fr", "serie_kw_en"}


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
        raise Exception(f"Error fetching series names: {e}") from e
    finally:
        conn.close()


# Fonction pour obtenir une page de noms de séries, triés par nom
def fetch_series_names(db_path: StrPath, limit: int | None = None, offset: int = 0) -> list[str]:
    conn = connect_to_database(db_path)
    try:
        cursor = conn.execute(
            "SELECT serie_nom FROM series ORDER BY serie_nom LIMIT ? OFFSET ?;",
            (-1 if limit is None else limit, offset),
        )
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


# Fonction pour compter les séries de la base
def count_series(db_path: StrPath) -> int:
    conn = connect_to_database(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM series;").fetchone()[0]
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
def update_database_with_keywords(
    conn: sqlite3.Connection,
    cursor: sqlite3.Cursor,
    series_names: list[str],
    series_top_terms: dict[int, str],
    keyword_column: str,
) -> None:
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
        cursor.execute(
            f"""
            UPDATE series
            SET {keyword_column} = ?
            WHERE serie_nom = ?;
        """,
            (keywords, serie_name),
        )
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
    return set(text.lower().split(", "))  # Divise la chaîne de mots-clés en un set


# Fonction pour initialiser l'instance des embeddings txtai
def initialize_embeddings() -> txtai.embeddings.Embeddings:
    embeddings = txtai.embeddings.Embeddings()
    return embeddings


# Fonction pour sauvegarder les embeddings au format txtai, avec les lignes associées en JSON
def save_embeddings(embeddings: txtai.embeddings.Embeddings, rows: SeriesRows, index_path: StrPath) -> None:
    embeddings.save(str(index_path))
    # Écrit en dernier : sa présence indique que l'index est complet
    with open(Path(index_path) / ROWS_FILENAME, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)


# Fonction pour vérifier qu'un index complet existe dans le dossier
def embeddings_exist(index_path: StrPath) -> bool:
    return (Path(index_path) / ROWS_FILENAME).is_file()


# Fonction pour charger les embeddings et les lignes sauvegardés par save_embeddings
def load_embeddings(index_path: StrPath) -> tuple[txtai.embeddings.Embeddings, SeriesRows]:
    embeddings = initialize_embeddings()
    embeddings.load(str(index_path))
    with open(Path(index_path) / ROWS_FILENAME, encoding="utf-8") as f:
        rows = [tuple(row) for row in json.load(f)]
    return embeddings, rows


# Fonction pour créer et sauvegarder les embeddings dans un dossier au format txtai
def create_and_save_embeddings(
    db_path: StrPath, name_column: str, subtitle_column: str, index_path: StrPath
) -> tuple[txtai.embeddings.Embeddings, SeriesRows]:
    # Initialiser les embeddings
    embeddings = initialize_embeddings()

    # Connexion à la base de données
    conn = connect_to_database(db_path)
    cursor = conn.cursor()

    rows = fetch_series_data(cursor, name_column, subtitle_column)

    # Indexer les sous-titres dans txtai
    data = [row[1] for row in rows]  # Extraction des sous-titres
    embeddings.index((i, text, None) for i, text in enumerate(data))

    # Sauvegarder les embeddings et les données dans le dossier de l'index
    save_embeddings(embeddings, rows, index_path)

    conn.close()

    return embeddings, rows


# Fonction principale pour charger ou créer les embeddings
def load_or_create_embeddings(
    db_path: StrPath, name_column: str, subtitle_column: str, index_path: StrPath
) -> tuple[txtai.embeddings.Embeddings, SeriesRows]:
    if embeddings_exist(index_path):
        # Charger les embeddings à partir du dossier de l'index
        return load_embeddings(index_path)
    else:
        return create_and_save_embeddings(db_path, name_column, subtitle_column, index_path)
