import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utile


# Check si 'serie_note' col exist et la creer sinon
def ensure_rating_column(db_path):
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(series);")
        columns = [col[1] for col in cursor.fetchall()]
        if 'serie_note' not in columns:
            cursor.execute("ALTER TABLE series ADD COLUMN serie_note REAL;")
            conn.commit()
    except Exception as e:
        raise Exception(f"Error ensuring column exists: {e}")
    finally:
        conn.close()

# rater un serie
def rate_series(series_name, rating, db_path):
    # test is serie_note existe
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
            (rating, series_name)
        )
        conn.commit()

        if cursor.rowcount == 0:
            raise Exception(f"Series '{series_name}' not found in the database.")
    except Exception as e:
        raise Exception(f"Error rating series: {e}")
    finally:
        conn.close()


# Obtennir touts les series
def fetch_rated_series(db_path):
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        # Ensure the `serie_note` column exists
        cursor.execute("PRAGMA table_info(series);")
        columns = [col[1] for col in cursor.fetchall()]
        if 'serie_note' not in columns:
            return "aucun series noter"

        # Fetch rated series
        cursor.execute("SELECT serie_nom, serie_note FROM series WHERE serie_note IS NOT NULL;")
        return {serie: note for serie, note in cursor.fetchall()}
    except Exception as e:
        raise Exception(f"Error fetching rated series: {e}")
    finally:
        conn.close()

