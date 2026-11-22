"""Chemins centralisés du projet, résolus à partir de l'emplacement de ce fichier."""
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"

DB_PATH = DATA_DIR / "subtitleData.db"
TEST_DB_PATH = DATA_DIR / "test_series.db"
SUBTITLES_DIR = DATA_DIR / "subtitles"

EMBEDDINGS_PATHS = {
    "fr": SRC_DIR / "precomputed_embeddings_fr.pkl",
    "en": SRC_DIR / "precomputed_embeddings_en.pkl",
}

# Paramètres par défaut de la recherche
SEARCH_TOP_N = 3          # nombre de séries renvoyées
SEARCH_KEYWORD_BONUS = 0.3  # bonus ajouté au score pour chaque mot-clé de la requête trouvé dans la série
