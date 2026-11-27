import pytest

from src.evaluation.evaluate import QUERIES_PATH, evaluate, load_queries, precision_at_k, success_at_k


def test_precision_at_k():
    assert precision_at_k(["a", "b", "c"], {"a", "c"}, 3) == 2 / 3


def test_precision_at_1():
    assert precision_at_k(["a", "b"], {"b"}, 1) == 0


def test_precision_at_k_moins_de_resultats_que_k():
    assert precision_at_k(["a"], {"a"}, 3) == 1 / 3


def test_precision_at_k_invalide():
    with pytest.raises(ValueError):
        precision_at_k(["a"], {"a"}, 0)


def test_success_at_k():
    assert success_at_k(["a", "b", "c"], {"c"}, 3) == 1
    assert success_at_k(["a", "b", "c"], {"c"}, 2) == 0


def test_load_queries_format():
    queries = load_queries(QUERIES_PATH)
    assert len(queries) > 0
    for annotated in queries:
        assert annotated["query"]
        assert annotated["lang"] in ("fr", "en")
        assert annotated["relevant"]


def test_evaluate_moyennes():
    queries = [
        {"query": "q1", "lang": "en", "relevant": ["a"]},
        {"query": "q2", "lang": "en", "relevant": ["x"]},
    ]
    report = evaluate(queries, lambda query, lang, top_n: ["a", "b", "c"][:top_n], ks=[1, 3])
    assert report["precision"] == {1: 0.5, 3: 1 / 6}
    assert report["success"] == {1: 0.5, 3: 0.5}


def test_evaluate_ignore_les_series_hors_corpus():
    queries = [
        {"query": "q1", "lang": "en", "relevant": ["a", "absente"]},
        {"query": "q2", "lang": "en", "relevant": ["absente"]},
    ]
    report = evaluate(queries, lambda query, lang, top_n: ["a"], ks=[1], corpus={"en": {"a", "b"}})
    assert len(report["queries"]) == 1
    assert report["precision"][1] == 1
