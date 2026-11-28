"""
Chemins et paramètres centralisés du projet.

Les chemins sont résolus à partir de l'emplacement de ce fichier, ce qui permet de lancer les scripts
depuis n'importe quel dossier. Ils peuvent être changés avec des variables d'environnement :
- DB_PATH : base SQLite (par défaut data/subtitleData.db) ;
- EMBEDDINGS_DIR : dossier des index txtai (par défaut data/).
"""

import os
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"

DB_PATH = Path(os.environ.get("DB_PATH") or DATA_DIR / "subtitleData.db")
TEST_DB_PATH = DATA_DIR / "test_series.db"
SUBTITLES_DIR = DATA_DIR / "subtitles"

# Dossiers des index txtai (générés au premier lancement, non versionnés)
EMBEDDINGS_DIR = Path(os.environ.get("EMBEDDINGS_DIR") or DATA_DIR)
EMBEDDINGS_PATHS = {
    "fr": EMBEDDINGS_DIR / "embeddings_keywords_fr",
    "en": EMBEDDINGS_DIR / "embeddings_keywords_en",
}

# Paramètres par défaut de la recherche
SEARCH_TOP_N = 3  # nombre de séries renvoyées
SEARCH_KEYWORD_BONUS = 0.3  # bonus ajouté au score pour chaque mot-clé de la requête trouvé dans la série

# Méthode d'indexation utilisée par l'API : "keywords" (mots-clés TF-IDF) ou "excerpts" (extraits de sous-titres).
# Peut être changée sans modifier le code avec la variable d'environnement TVSEARCH_INDEX_METHOD.
INDEX_METHOD = os.environ.get("TVSEARCH_INDEX_METHOD", "keywords")
EXCERPT_WORDS = 100  # nombre de mots par extrait
EXCERPTS_PER_SERIES = 50  # nombre maximal d'extraits indexés par série
EXCERPT_EMBEDDINGS_PATHS = {
    "fr": EMBEDDINGS_DIR / "embeddings_excerpts_fr",
    "en": EMBEDDINGS_DIR / "embeddings_excerpts_en",
}

# Recommandations : une série est considérée comme appréciée à partir de cette note (sur 10)
RECOMMEND_MIN_RATING = 7

# Pagination des listes renvoyées par l'API
PAGE_SIZE = 50
MAX_PAGE_SIZE = 200

# Métadonnées récupérées depuis TMDB (clé d'API dans la variable d'environnement TMDB_API_KEY)
TMDB_API_URL = "https://api.themoviedb.org/3"
TMDB_LANGUAGE = "fr-FR"
TMDB_TITLES_PATH = SRC_DIR / "metadata" / "titles.json"

# Interface web servie par l'API : la page statique par défaut, ou le build Vite (frontend/dist)
STATIC_DIR = SRC_DIR / "API" / "static"
IMAGES_DIR = STATIC_DIR / "images"
FRONTEND_DIR = Path(os.environ.get("TVSEARCH_FRONTEND_DIR", STATIC_DIR))
