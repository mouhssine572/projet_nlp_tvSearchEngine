import sqlite3
import zipfile
from pathlib import Path

import pytest

from src.data_cleaning import (
    archive_utils,
    database_builder,
    database_clean,
    database_prep,
    subtitle_cleaning,
    text_preprocessing,
)
from src.data_cleaning.database_test_prep import create_test_database
from src.data_cleaning.encoding_utils import detect_encoding
from src.data_cleaning.language_detection import detect_file_language, detect_text_language

TEST_DB = Path(__file__).parent / "test_series.db"

TEXT_FR = "Le vampire attend dans la nuit noire. Elle a peur de sortir de la maison, mais il faut partir."
TEXT_EN = "The vampire is waiting in the dark night. She is afraid to leave the house, but they have to go."


def srt(text: str) -> str:
    """Fichier .srt d'un seul sous-titre."""
    return f"1\n00:00:01,000 --> 00:00:04,000\n<i>{text}</i>\n\n"


# --- Détection de la langue et de l'encodage ---


def test_detect_text_language():
    assert detect_text_language(TEXT_FR)[0] == "fr"
    assert detect_text_language(TEXT_EN)[0] == "en"


def test_detect_text_language_vide():
    with pytest.raises(ValueError):
        detect_text_language("")


def test_detect_file_language(tmp_path):
    path = tmp_path / "sub.txt"
    path.write_text(TEXT_FR, encoding="latin-1")
    language, possible_languages = detect_file_language(path)
    assert language == "fr"
    assert possible_languages[0].lang == "fr"


def test_detect_file_language_fichier_absent(tmp_path):
    with pytest.raises(FileNotFoundError):
        detect_file_language(tmp_path / "absent.srt")


def test_detect_encoding_fichier_vide(tmp_path):
    path = tmp_path / "vide.txt"
    path.write_bytes(b"")
    assert detect_encoding(path) == "utf-8"


# --- Nettoyage des sous-titres ---


def test_clean_text():
    assert subtitle_cleaning.clean_text("<i>Hello (World)!</i>  42 l'été") == "hello world l'été"


def test_clean_subtitles(tmp_path):
    path = tmp_path / "ep1.srt"
    path.write_text(srt("Bonjour,  Monde !") + "2\n00:00:05,000 --> 00:00:06,000\nÀ demain.\n", encoding="utf-8")
    assert subtitle_cleaning.clean_subtitles(path) == "bonjour monde à demain"


def test_text_preprocessing_clean_text():
    assert text_preprocessing.clean_text("le vampire et la nuit", "fr") == "vampire nuit"
    assert text_preprocessing.clean_text("the vampire", "de") == "the vampire"  # langue non gérée : pas de filtre
    assert text_preprocessing.clean_text(None, "en") == ""


def test_text_preprocessing_detect_language():
    assert text_preprocessing.detect_language(TEXT_EN) == "en"
    assert text_preprocessing.detect_language("") == "unknown"


# --- Archives ---


def test_unzip_all_folder(tmp_path):
    series = tmp_path / "lost"
    series.mkdir()
    with zipfile.ZipFile(series / "s1.zip", "w") as archive:
        archive.writestr("ep1.srt", srt(TEXT_EN))
    (series / "bad.zip").write_bytes(b"not a zip")

    assert archive_utils.unzip_all_folder(tmp_path) == ["bad.zip"]
    assert (series / "ep1.srt").is_file()


def test_delete_txt_files(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.srt").write_text("x")
    archive_utils.delete_txt_files(tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == ["b.srt"]


# --- Construction de la base ---


@pytest.fixture
def subtitles_dir(tmp_path):
    """Deux séries : 'lost' (fr + en + un fichier illisible) et 'dexter' (en seulement)."""
    root = tmp_path / "subtitles"
    lost = root / "lost"
    lost.mkdir(parents=True)
    (lost / "ep1.fr.srt").write_text(srt(TEXT_FR), encoding="utf-8")
    (lost / "ep1.en.srt").write_text(srt(TEXT_EN), encoding="utf-8")
    (lost / "ep2.en.srt").write_text(srt(TEXT_EN), encoding="utf-8")
    (lost / "vide.srt").write_text("", encoding="utf-8")
    dexter = root / "dexter"
    dexter.mkdir()
    (dexter / "ep1.srt").write_text(srt(TEXT_EN), encoding="utf-8")
    (root / "notes.txt").write_text("pas une série")
    return root


def test_group_subtitles_by_series(subtitles_dir):
    ignored = subtitle_cleaning.group_subtitles_by_series(subtitles_dir)

    assert ignored == 1  # vide.srt
    lost_en = (subtitles_dir / "lost" / "subtitles_en.txt").read_text(encoding="utf-8")
    assert lost_en.count("the vampire is waiting") == 2
    assert (subtitles_dir / "lost" / "subtitles_fr.txt").read_text(encoding="utf-8").startswith("le vampire")
    assert not (subtitles_dir / "dexter" / "subtitles_fr.txt").exists()


def test_create_and_fill_database(subtitles_dir, tmp_path):
    db_path = tmp_path / "series.db"
    subtitle_cleaning.group_subtitles_by_series(subtitles_dir)
    database_builder.create_database(db_path)

    inserted = database_builder.insert_into_database(db_path, subtitles_dir)

    assert inserted == ["dexter", "lost"]
    conn = sqlite3.connect(db_path)
    query = "SELECT serie_nom, serie_sub_fr, serie_sub_en FROM series"
    rows = {name: (fr, en) for name, fr, en in conn.execute(query)}
    conn.close()
    assert rows["dexter"][0] is None  # pas de sous-titres français
    assert rows["lost"][0].startswith("le vampire")


def test_create_test_database(tmp_path):
    test_db = tmp_path / "petite.db"
    assert create_test_database(TEST_DB, test_db, ["lost", "dexter", "absente"]) == 2

    conn = sqlite3.connect(test_db)
    names = sorted(row[0] for row in conn.execute("SELECT serie_nom FROM series"))
    conn.close()
    assert names == ["dexter", "lost"]


def test_prepare_database(subtitles_dir, tmp_path):
    db_path = tmp_path / "series.db"
    database_prep.prepare_database(subtitles_dir, db_path)

    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM series").fetchone()[0] == 2
    conn.close()


def test_clean_database(subtitles_dir, tmp_path, monkeypatch):
    # Lemmatisation remplacée (elle demande des ressources NLTK téléchargées) : on vérifie le filtrage des mots vides
    monkeypatch.setattr(text_preprocessing, "ensure_nltk_resources", lambda: None)
    monkeypatch.setattr(text_preprocessing, "lemmatize_text", str.upper)
    db_path = tmp_path / "series.db"
    database_prep.prepare_database(subtitles_dir, db_path)

    assert database_clean.clean_database(db_path) == 2

    conn = sqlite3.connect(db_path)
    fr, en = conn.execute("SELECT serie_sub_fr, serie_sub_en FROM series WHERE serie_nom = 'lost'").fetchone()
    conn.close()
    assert fr.startswith("VAMPIRE ATTEND NUIT NOIRE")
    assert en.startswith("VAMPIRE WAITING DARK NIGHT")
