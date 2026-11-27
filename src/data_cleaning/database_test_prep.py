import logging
import os
import sqlite3
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import DB_PATH, TEST_DB_PATH

logger = logging.getLogger(__name__)


def create_test_database(db_path, test_db_path, series_names):
    """
    Copies the rows of the given series from the main database at db_path into a smaller
    test database at test_db_path, creating its 'series' table if needed.
    """
    # Connect to the main database
    conn_main = sqlite3.connect(db_path)
    cursor_main = conn_main.cursor()

    # Connect to the test database
    conn_test = sqlite3.connect(test_db_path)
    cursor_test = conn_test.cursor()

    # Create the table in the test database (identical to the main database)
    cursor_test.execute("""CREATE TABLE IF NOT EXISTS series (
                            serie_id INTEGER PRIMARY KEY,
                            serie_name TEXT,
                            serie_sub_fr TEXT,
                            serie_sub_en TEXT,
                            serie_kw_fr TEXT,
                            serie_kw_en TEXT
                        )""")

    # Select the requested series from the main database
    cursor_main.execute(
        """SELECT * FROM series WHERE serie_name IN (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", tuple(series_names)
    )

    # Fetch all rows corresponding to the requested series
    rows = cursor_main.fetchall()

    # Insert the rows into the test database
    cursor_test.executemany(
        """INSERT INTO series (serie_id, serie_name, serie_sub_fr, serie_sub_en, serie_kw_fr, serie_kw_en)
                               VALUES (?, ?, ?, ?, ?, ?)""",
        rows,
    )

    # Commit the changes and close the connections
    conn_test.commit()
    conn_main.close()
    conn_test.close()

    logger.info("Test database created at %s with %d series.", test_db_path, len(rows))


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

# List of series to extract
series_names = [
    "breakingbad",
    "lost",
    "californication",
    "thevampirediaries",
    "thesopranos",
    "prisonbreak",
    "greysanatomy",
    "friends",
    "futurama",
    "dexter",
]

# Paths to the databases
db_path = DB_PATH
test_db_path = TEST_DB_PATH

# Create the test database
create_test_database(db_path, test_db_path, series_names)
