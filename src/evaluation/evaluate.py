"""
Évalue la pertinence du moteur de recherche sur le jeu de requêtes annotées (queries.json).

Usage (depuis la racine du projet) :
    python -m src.evaluation.evaluate
    python -m src.evaluation.evaluate --k 1 3 5
    # Compare les deux méthodes d'indexation, construites à partir de la même base
    python -m src.evaluation.evaluate --db tests/test_series.db --methods keywords excerpts
"""

import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

from src.config import DATA_DIR, DB_PATH, SEARCH_KEYWORD_BONUS
from src.search_engine.indexing import INDEX_METHODS, IndexMethod, get_index_path, load_or_create_index
from src.search_engine.query_processing import Lang
from src.search_engine.search_engine_functions import search_series
from src.utile import StrPath

QUERIES_PATH = Path(__file__).resolve().parent / "queries.json"

# Fonction de recherche : (requête, langue, nombre de résultats) -> noms des séries trouvées, dans l'ordre
SearchFunction = Callable[[str, Lang, int], list[str]]


class AnnotatedQuery(TypedDict):
    query: str
    lang: Lang
    relevant: list[str]


def load_queries(path: Path = QUERIES_PATH) -> list[AnnotatedQuery]:
    """Charge le jeu de requêtes annotées."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def precision_at_k(results: list[str], relevant: set[str], k: int) -> float:
    """Proportion de séries pertinentes parmi les k premiers résultats."""
    if k <= 0:
        raise ValueError("k must be positive")
    return sum(1 for serie in results[:k] if serie in relevant) / k


def success_at_k(results: list[str], relevant: set[str], k: int) -> float:
    """1 si au moins une série pertinente est dans les k premiers résultats, 0 sinon."""
    return float(any(serie in relevant for serie in results[:k]))


def evaluate(
    queries: list[AnnotatedQuery], search: SearchFunction, ks: list[int], corpus: dict[Lang, set[str]] | None = None
) -> dict:
    """
    Calcule la précision à k et le succès à k pour chaque requête, puis leur moyenne.
    Si `corpus` est donné, les séries pertinentes absentes de l'index sont ignorées,
    ainsi que les requêtes qui n'ont plus aucune série pertinente.
    """
    details = []
    for annotated in queries:
        relevant = set(annotated["relevant"])
        if corpus is not None:
            relevant &= corpus[annotated["lang"]]
        if not relevant:
            continue
        results = search(annotated["query"], annotated["lang"], max(ks))
        details.append(
            {
                "query": annotated["query"],
                "lang": annotated["lang"],
                "results": results,
                "precision": {k: precision_at_k(results, relevant, k) for k in ks},
                "success": {k: success_at_k(results, relevant, k) for k in ks},
            }
        )

    def mean(metric: str, k: int) -> float:
        return sum(d[metric][k] for d in details) / len(details) if details else 0.0

    return {
        "queries": details,
        "precision": {k: mean("precision", k) for k in ks},
        "success": {k: mean("success", k) for k in ks},
    }


def print_report(report: dict, ks: list[int]) -> None:
    """Affiche les résultats requête par requête puis les moyennes."""
    for d in report["queries"]:
        scores = " ".join(f"P@{k}={d['precision'][k]:.2f}" for k in ks)
        print(f"[{d['lang']}] {d['query']:<45} {scores}  -> {', '.join(d['results'])}")
    print(f"\n{len(report['queries'])} requêtes évaluées")
    for k in ks:
        print(f"P@{k} moyenne : {report['precision'][k]:.2f} | succès@{k} : {report['success'][k]:.2f}")


def index_path_for(db_path: Path, lang: Lang, method: IndexMethod) -> StrPath:
    """Index de production pour la base principale, index séparé (dans data/evaluation) pour une autre base."""
    if db_path.resolve() == DB_PATH.resolve():
        return get_index_path(lang, method)
    return DATA_DIR / "evaluation" / f"{db_path.stem}_{method}_{lang}"


def evaluate_method(
    db_path: Path,
    method: IndexMethod,
    queries: list[AnnotatedQuery],
    ks: list[int],
    keyword_bonus: float = SEARCH_KEYWORD_BONUS,
) -> dict:
    """Charge (ou construit) l'index de la méthode puis évalue la recherche sur les requêtes."""
    indexes = {}
    for lang in ("fr", "en"):
        index_path = index_path_for(db_path, lang, method)
        Path(index_path).parent.mkdir(parents=True, exist_ok=True)
        indexes[lang] = load_or_create_index(db_path, lang, method, index_path)
    corpus = {lang: {name for name, _ in rows} for lang, (_, rows) in indexes.items()}

    def search(query: str, lang: Lang, top_n: int) -> list[str]:
        embeddings, rows = indexes[lang]
        results = search_series(
            query,
            db_path,
            "serie_nom",
            f"serie_kw_{lang}",
            "",
            embeddings,
            rows,
            lang=lang,
            top_n=top_n,
            keyword_bonus=keyword_bonus,
        )
        return [result.serie for result in results]

    return evaluate(queries, search, ks, corpus)


def main() -> None:
    parser = argparse.ArgumentParser(description="Évalue la pertinence du moteur de recherche.")
    parser.add_argument("--k", type=int, nargs="+", default=[1, 3], help="valeurs de k (défaut : 1 3)")
    parser.add_argument("--queries", type=Path, default=QUERIES_PATH, help="fichier de requêtes annotées")
    parser.add_argument("--db", type=Path, default=DB_PATH, help="base SQLite des séries")
    parser.add_argument(
        "--methods",
        nargs="+",
        choices=INDEX_METHODS,
        default=["keywords"],
        help="méthodes d'indexation à évaluer (défaut : keywords)",
    )
    parser.add_argument(
        "--keyword-bonus",
        type=float,
        default=SEARCH_KEYWORD_BONUS,
        help=f"bonus par mot-clé trouvé (défaut : {SEARCH_KEYWORD_BONUS}, 0 pour comparer les embeddings seuls)",
    )
    args = parser.parse_args()

    queries = load_queries(args.queries)
    reports = {}
    for method in args.methods:
        print(f"=== Méthode : {method} ===")
        reports[method] = evaluate_method(args.db, method, queries, args.k, args.keyword_bonus)
        print_report(reports[method], args.k)
        print()

    if len(reports) > 1:
        print("=== Comparaison ===")
        print("méthode    " + " ".join(f"P@{k:<5} succès@{k:<3}" for k in args.k))
        for method, report in reports.items():
            print(
                f"{method:<10} "
                + " ".join(f"{report['precision'][k]:<7.2f} {report['success'][k]:<9.2f}" for k in args.k)
            )


if __name__ == "__main__":
    main()
