"""
Récupère l'année de première diffusion et les genres de chaque série depuis l'API de TMDB
(https://developer.themoviedb.org) et les enregistre dans les colonnes serie_annee et serie_genre.

Utilisation, depuis la racine du projet :
    export TMDB_API_KEY=<clé d'API v3>
    python -m src.metadata.tmdb [--db data/subtitleData.db] [--overwrite]

Les noms des séries de la base (ex. "breakingbad") sont associés à leur titre et à leur année
dans src/metadata/titles.json, pour que la recherche TMDB trouve la bonne série.
"""

import argparse
import json
import logging
import os
import sqlite3
import urllib.parse
import urllib.request
from collections.abc import Callable

from src import utile
from src.config import DB_PATH, TMDB_API_URL, TMDB_LANGUAGE, TMDB_TITLES_PATH
from src.utile import StrPath

logger = logging.getLogger(__name__)

# Année et genres (séparés par des virgules) d'une série
Metadata = tuple[int | None, str | None]
# Fonction qui appelle l'API : (chemin, paramètres) -> réponse JSON
Fetcher = Callable[[str, dict[str, str]], dict]


def ensure_metadata_columns(db_path: StrPath) -> None:
    """Ajoute les colonnes serie_annee et serie_genre à la table series si elles n'existent pas."""
    conn = utile.connect_to_database(db_path)
    try:
        columns = {col[1] for col in conn.execute("PRAGMA table_info(series);")}
        if "serie_annee" not in columns:
            conn.execute("ALTER TABLE series ADD COLUMN serie_annee INTEGER;")
        if "serie_genre" not in columns:
            conn.execute("ALTER TABLE series ADD COLUMN serie_genre TEXT;")
        conn.commit()
    finally:
        conn.close()


def fetch_metadata(db_path: StrPath, series_names: list[str]) -> dict[str, Metadata]:
    """Métadonnées des séries demandées. Renvoie un dictionnaire vide si les colonnes n'existent pas encore."""
    if not series_names:
        return {}
    conn = utile.connect_to_database(db_path)
    try:
        columns = {col[1] for col in conn.execute("PRAGMA table_info(series);")}
        if not {"serie_annee", "serie_genre"} <= columns:
            return {}
        placeholders = ", ".join("?" for _ in series_names)
        rows = conn.execute(
            f"SELECT serie_nom, serie_annee, serie_genre FROM series WHERE serie_nom IN ({placeholders});",
            series_names,
        ).fetchall()
        return {name: (year, genre) for name, year, genre in rows}
    finally:
        conn.close()


def make_fetcher(api_key: str, language: str = TMDB_LANGUAGE, timeout: float = 10) -> Fetcher:
    """Crée une fonction qui appelle l'API de TMDB avec la clé et la langue données."""

    def fetch(path: str, params: dict[str, str]) -> dict:
        query = urllib.parse.urlencode({**params, "api_key": api_key, "language": language})
        with urllib.request.urlopen(f"{TMDB_API_URL}{path}?{query}", timeout=timeout) as response:
            return json.load(response)

    return fetch


def fetch_genres(fetch: Fetcher) -> dict[int, str]:
    """Correspondance identifiant -> nom des genres de séries de TMDB."""
    return {genre["id"]: genre["name"] for genre in fetch("/genre/tv/list", {}).get("genres", [])}


def parse_tv_result(result: dict, genres: dict[int, str]) -> Metadata:
    """Extrait l'année et les genres d'un résultat de recherche TMDB."""
    first_air_date = result.get("first_air_date") or ""
    year = int(first_air_date[:4]) if first_air_date[:4].isdigit() else None
    names = [genres[genre_id] for genre_id in result.get("genre_ids", []) if genre_id in genres]
    return year, ", ".join(names) or None


def search_tv(fetch: Fetcher, title: str, year: int | None = None) -> dict | None:
    """Premier résultat de la recherche TMDB pour ce titre (filtré par année si possible)."""
    if year is not None:
        results = fetch("/search/tv", {"query": title, "first_air_date_year": str(year)}).get("results", [])
        if results:
            return results[0]
    results = fetch("/search/tv", {"query": title}).get("results", [])
    return results[0] if results else None


def load_titles(path: StrPath = TMDB_TITLES_PATH) -> dict[str, dict]:
    """Titre et année de chaque série, indexés par le nom utilisé dans la base."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def update_metadata(db_path: StrPath, fetch: Fetcher, titles: dict[str, dict], overwrite: bool = False) -> int:
    """
    Récupère les métadonnées des séries de la base et les enregistre. Les séries qui ont déjà une année
    sont ignorées, sauf si `overwrite` est vrai. Renvoie le nombre de séries mises à jour.
    """
    ensure_metadata_columns(db_path)
    genres = fetch_genres(fetch)
    conn = utile.connect_to_database(db_path)
    try:
        query = "SELECT serie_nom FROM series" + ("" if overwrite else " WHERE serie_annee IS NULL")
        names = [row[0] for row in conn.execute(query + ";")]
        updated = 0
        for name in names:
            info = titles.get(name, {})
            result = search_tv(fetch, info.get("title", name), info.get("year"))
            if result is None:
                logger.warning("No TMDB result for %s", name)
                continue
            year, genre = parse_tv_result(result, genres)
            conn.execute("UPDATE series SET serie_annee = ?, serie_genre = ? WHERE serie_nom = ?;", (year, genre, name))
            updated += 1
            logger.info("%s: %s (%s, %s)", name, result.get("name"), year, genre)
        conn.commit()
        return updated
    except sqlite3.Error as e:
        raise RuntimeError(f"Error updating metadata: {e}") from e
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Récupère l'année et les genres des séries depuis TMDB.")
    parser.add_argument("--db", default=DB_PATH, help="base SQLite des séries")
    parser.add_argument("--language", default=TMDB_LANGUAGE, help=f"langue des genres (défaut : {TMDB_LANGUAGE})")
    parser.add_argument("--overwrite", action="store_true", help="met aussi à jour les séries qui ont une année")
    args = parser.parse_args()

    api_key = os.environ.get("TMDB_API_KEY")
    if not api_key:
        parser.error("la variable d'environnement TMDB_API_KEY doit contenir une clé d'API TMDB")

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    updated = update_metadata(args.db, make_fetcher(api_key, args.language), load_titles(), args.overwrite)
    print(f"{updated} séries mises à jour")


if __name__ == "__main__":
    main()
