import shutil
from pathlib import Path

import pytest

from src.utile import create_and_save_embeddings

TEST_DB = Path(__file__).parent / "test_series.db"


@pytest.fixture
def db_copy(tmp_path):
    """Copie de la base de test, pour les tests qui la modifient (notes, métadonnées)."""
    path = tmp_path / "test_series.db"
    shutil.copy(TEST_DB, path)
    return path


@pytest.fixture(scope="session")
def keyword_indexes(tmp_path_factory):
    """Index de mots-clés (fr et en) de la base de test, construits une seule fois pour tous les tests."""
    folder = tmp_path_factory.mktemp("indexes")
    return {
        lang: create_and_save_embeddings(TEST_DB, "serie_nom", f"serie_kw_{lang}", folder / f"keywords_{lang}")
        for lang in ("fr", "en")
    }
