import os

import pytest

from src.search_engine.indexing import (check_index_method, create_and_save_excerpt_embeddings, excerpt_id,
                                        load_or_create_index, row_index_of, split_into_excerpts)

DB_PATH = os.path.join(os.path.dirname(__file__), 'test_series.db')


def test_split_into_excerpts():
    assert split_into_excerpts("a b c d e", 2, 10) == ["a b", "c d", "e"]

def test_split_into_excerpts_reparti_sur_tout_le_texte():
    text = " ".join(str(i) for i in range(100))
    excerpts = split_into_excerpts(text, 10, 3)
    assert excerpts == [" ".join(str(i) for i in range(start, start + 10)) for start in (0, 30, 60)]

@pytest.mark.parametrize("text", ["", None])
def test_split_into_excerpts_vide(text):
    assert split_into_excerpts(text, 10, 3) == []

def test_row_index_of():
    assert row_index_of(4) == 4
    assert row_index_of(excerpt_id(12, 3)) == 12

def test_check_index_method():
    assert check_index_method("excerpts") == "excerpts"
    with pytest.raises(ValueError):
        check_index_method("phrases")

def test_create_and_save_excerpt_embeddings(tmp_path):
    pkl_path = tmp_path / "excerpts.pkl"
    embeddings, rows = create_and_save_excerpt_embeddings(DB_PATH, 'serie_nom', 'serie_sub_en', 'serie_kw_en',
                                                          pkl_path, words_per_excerpt=50, max_excerpts=2)
    assert pkl_path.exists()
    assert len(rows) == 10
    assert embeddings.count() == 2 * len(rows)  # 2 extraits par série
    uid, _ = embeddings.search("vampire", 1)[0]
    assert rows[row_index_of(uid)][0] in {name for name, _ in rows}

def test_load_or_create_index_recharge_le_pkl(tmp_path):
    pkl_path = tmp_path / "excerpts.pkl"
    _, rows_crees = create_and_save_excerpt_embeddings(DB_PATH, 'serie_nom', 'serie_sub_fr', 'serie_kw_fr',
                                                       pkl_path, words_per_excerpt=50, max_excerpts=1)
    _, rows_charges = load_or_create_index(DB_PATH, "fr", "excerpts", pkl_path)
    assert rows_charges == rows_crees
