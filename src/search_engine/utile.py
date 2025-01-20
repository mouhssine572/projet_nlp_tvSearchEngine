import sqlite3
import txtai.embeddings


# Fonction pour se connecter à une base de données SQLite
def connect_to_database(db_path):
    return sqlite3.connect(db_path)

# Fonction pour récupérer les sous-titres et les noms des séries (subtitle_column peut etre serie_sub_fr/serie_sub_en)
def fetch_series_corpus(cursor, subtitle_column):
    cursor.execute(f"SELECT serie_nom, {subtitle_column} FROM series")
    rows = cursor.fetchall()
    series_names = [row[0] for row in rows]
    corpus_all = [row[1] for row in rows]
    return series_names, corpus_all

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

# Fonction pour récupérer les données des séries depuis la base de données
def fetch_series_data(cursor, name_column, subtitle_column):
    query = f"SELECT {name_column}, {subtitle_column} FROM series;"
    cursor.execute(query)
    return cursor.fetchall()




