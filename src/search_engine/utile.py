import sqlite3
import txtai.embeddings


# Fonction pour se connecter à une base de données SQLite
def connect_to_database(db_path):
    return sqlite3.connect(db_path)

# Fonction pour récupérer les données des séries depuis la base de données
def fetch_series_data(cursor, name_column='serie_nom', subtitle_column='serie_kw_fr'):
    query = f"SELECT {name_column}, {subtitle_column} FROM series;"
    cursor.execute(query)
    return cursor.fetchall()


