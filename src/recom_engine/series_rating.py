import sqlite3

from src import utile
from src.utile import StrPath


# Check if 'serie_note' column exists and create it if not
def ensure_rating_column(db_path: StrPath) -> None:
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(series);")
        columns = [col[1] for col in cursor.fetchall()]
        if "serie_note" not in columns:
            cursor.execute("ALTER TABLE series ADD COLUMN serie_note REAL;")
            conn.commit()
    except sqlite3.Error as e:
        raise RuntimeError(f"Error ensuring column exists: {e}") from e
    finally:
        conn.close()


# Rate a series
def rate_series(series_name: str, rating: float, db_path: StrPath) -> None:
    # Check if 'serie_note' exists
    ensure_rating_column(db_path)

    if not (1 <= rating <= 10):
        raise ValueError("Rating must be between 1 and 10.")

    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE series
            SET serie_note = ?
            WHERE serie_nom = ?
            """,
            (rating, series_name),
        )
        conn.commit()
        updated_rows = cursor.rowcount
    except sqlite3.Error as e:
        raise RuntimeError(f"Error rating series: {e}") from e
    finally:
        conn.close()

    if updated_rows == 0:
        raise LookupError(f"Series '{series_name}' not found in the database.")


# Fetch all rated series
def fetch_rated_series(db_path: StrPath) -> dict[str, float]:
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        # Ensure the `serie_note` column exists
        cursor.execute("PRAGMA table_info(series);")
        columns = [col[1] for col in cursor.fetchall()]
        if "serie_note" not in columns:
            return {}

        # Fetch rated series
        cursor.execute("SELECT serie_nom, serie_note FROM series WHERE serie_note IS NOT NULL;")
        return {serie: note for serie, note in cursor.fetchall()}
    except sqlite3.Error as e:
        raise RuntimeError(f"Error fetching rated series: {e}") from e
    finally:
        conn.close()
