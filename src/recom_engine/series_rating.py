"""
Notes des séries, par utilisateur.

Les notes sont stockées dans deux tables :
- users (user_id) : un utilisateur, créé automatiquement à sa première note ;
- ratings (user_id, serie_id, rating, rated_at) : une note de 1 à 10 par utilisateur et par série.

Les anciennes notes de la colonne series.serie_note sont migrées vers la table ratings,
au nom de l'utilisateur DEFAULT_USER.
"""

import sqlite3

from src import utile
from src.utile import StrPath

# Utilisateur auquel sont attribuées les notes migrées depuis l'ancienne colonne serie_note
DEFAULT_USER = "default"

CREATE_TABLES = """
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS ratings (
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    serie_id INTEGER NOT NULL REFERENCES series(serie_id) ON DELETE CASCADE,
    rating REAL NOT NULL CHECK (rating BETWEEN 1 AND 10),
    rated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, serie_id)
);
"""


def migrate_legacy_ratings(conn: sqlite3.Connection) -> int:
    """
    Copie les notes de l'ancienne colonne series.serie_note dans la table ratings, puis supprime la colonne.
    Renvoie le nombre de notes migrées.
    """
    columns = [col[1] for col in conn.execute("PRAGMA table_info(series);")]
    if "serie_note" not in columns:
        return 0
    conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?);", (DEFAULT_USER,))
    cursor = conn.execute(
        """
        INSERT OR IGNORE INTO ratings (user_id, serie_id, rating)
        SELECT ?, serie_id, serie_note FROM series WHERE serie_note BETWEEN 1 AND 10;
        """,
        (DEFAULT_USER,),
    )
    conn.execute("ALTER TABLE series DROP COLUMN serie_note;")
    return cursor.rowcount


def ensure_rating_tables(db_path: StrPath) -> None:
    """Crée les tables users et ratings si elles n'existent pas et migre les anciennes notes."""
    conn = utile.connect_to_database(db_path)
    try:
        conn.executescript(CREATE_TABLES)
        migrate_legacy_ratings(conn)
        conn.commit()
    except sqlite3.Error as e:
        raise RuntimeError(f"Error creating rating tables: {e}") from e
    finally:
        conn.close()


def rate_series(series_name: str, rating: float, db_path: StrPath, user_id: str) -> None:
    """Enregistre (ou remplace) la note d'un utilisateur pour une série."""
    if not (1 <= rating <= 10):
        raise ValueError("Rating must be between 1 and 10.")
    ensure_rating_tables(db_path)

    conn = utile.connect_to_database(db_path)
    try:
        row = conn.execute("SELECT serie_id FROM series WHERE serie_nom = ?;", (series_name,)).fetchone()
        if row is None:
            raise LookupError(f"Series '{series_name}' not found in the database.")
        conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?);", (user_id,))
        conn.execute(
            """
            INSERT INTO ratings (user_id, serie_id, rating) VALUES (?, ?, ?)
            ON CONFLICT (user_id, serie_id) DO UPDATE SET rating = excluded.rating, rated_at = CURRENT_TIMESTAMP;
            """,
            (user_id, row[0], rating),
        )
        conn.commit()
    except sqlite3.Error as e:
        raise RuntimeError(f"Error rating series: {e}") from e
    finally:
        conn.close()


def delete_rating(series_name: str, db_path: StrPath, user_id: str) -> None:
    """Supprime la note d'un utilisateur pour une série. Lève LookupError si cette note n'existe pas."""
    ensure_rating_tables(db_path)
    conn = utile.connect_to_database(db_path)
    try:
        cursor = conn.execute(
            """
            DELETE FROM ratings
            WHERE user_id = ? AND serie_id IN (SELECT serie_id FROM series WHERE serie_nom = ?);
            """,
            (user_id, series_name),
        )
        conn.commit()
        deleted_rows = cursor.rowcount
    except sqlite3.Error as e:
        raise RuntimeError(f"Error deleting rating: {e}") from e
    finally:
        conn.close()

    if deleted_rows == 0:
        raise LookupError(f"User '{user_id}' has not rated '{series_name}'.")


def fetch_rated_series(db_path: StrPath, user_id: str, limit: int | None = None, offset: int = 0) -> dict[str, float]:
    """Notes d'un utilisateur ({nom de la série: note}), triées par nom de série et éventuellement paginées."""
    ensure_rating_tables(db_path)
    conn = utile.connect_to_database(db_path)
    try:
        cursor = conn.execute(
            """
            SELECT s.serie_nom, r.rating FROM ratings r JOIN series s ON s.serie_id = r.serie_id
            WHERE r.user_id = ? ORDER BY s.serie_nom LIMIT ? OFFSET ?;
            """,
            (user_id, -1 if limit is None else limit, offset),
        )
        return dict(cursor.fetchall())
    except sqlite3.Error as e:
        raise RuntimeError(f"Error fetching rated series: {e}") from e
    finally:
        conn.close()


def count_rated_series(db_path: StrPath, user_id: str) -> int:
    """Nombre de séries notées par un utilisateur."""
    ensure_rating_tables(db_path)
    conn = utile.connect_to_database(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM ratings WHERE user_id = ?;", (user_id,)).fetchone()[0]
    finally:
        conn.close()
