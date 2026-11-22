"""
Évalue la pertinence du moteur de recherche sur le jeu de requêtes annotées (queries.json).

Usage (depuis la racine du projet) :
    python -m src.evaluation.evaluate
    python -m src.evaluation.evaluate --k 1 3 5
"""
import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

from src.config import DB_PATH, EMBEDDINGS_PATHS
from src.search_engine.query_processing import Lang
from src.search_engine.search_engine_functions import search_series
from src.utile import load_or_create_embeddings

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


def evaluate(queries: list[AnnotatedQuery], search: SearchFunction, ks: list[int],
             corpus: dict[Lang, set[str]] | None = None) -> dict:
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
        details.append({
            "query": annotated["query"],
            "lang": annotated["lang"],
            "results": results,
            "precision": {k: precision_at_k(results, relevant, k) for k in ks},
            "success": {k: success_at_k(results, relevant, k) for k in ks},
        })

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


def main() -> None:
    parser = argparse.ArgumentParser(description="Évalue la pertinence du moteur de recherche.")
    parser.add_argument("--k", type=int, nargs="+", default=[1, 3], help="valeurs de k (défaut : 1 3)")
    parser.add_argument("--queries", type=Path, default=QUERIES_PATH, help="fichier de requêtes annotées")
    args = parser.parse_args()

    indexes = {lang: load_or_create_embeddings(DB_PATH, "serie_nom", f"serie_kw_{lang}", path)
               for lang, path in EMBEDDINGS_PATHS.items()}
    corpus = {lang: {name for name, _ in rows} for lang, (_, rows) in indexes.items()}

    def search(query: str, lang: Lang, top_n: int) -> list[str]:
        embeddings, rows = indexes[lang]
        results = search_series(query, DB_PATH, "serie_nom", f"serie_kw_{lang}", EMBEDDINGS_PATHS[lang],
                                embeddings, rows, lang=lang, top_n=top_n)
        return [result.serie for result in results]

    print_report(evaluate(load_queries(args.queries), search, args.k, corpus), args.k)


if __name__ == "__main__":
    main()
