import pytest

from src.search_engine.query_processing import (
    detect_query_language,
    extract_excerpt,
    normalize_query,
    normalize_word,
    remove_stopwords,
    strip_accents,
    tokenize_query,
)

# --- Normalisation ---


def test_strip_accents():
    assert strip_accents("épée à côté") == "epee a cote"


def test_normalize_word():
    assert normalize_word("  Trinité ") == "trinite"


def test_tokenize_query_minuscules():
    assert tokenize_query("Vampire NUIT") == ["vampire", "nuit"]


def test_tokenize_query_espaces_et_virgules():
    assert tokenize_query("vampire, nuit,sang  hôpital") == ["vampire", "nuit", "sang", "hôpital"]


def test_tokenize_query_ponctuation():
    assert tokenize_query("drogue ! (police)") == ["drogue", "police"]


@pytest.mark.parametrize("query", ["", "   ", ", ,"])
def test_tokenize_query_vide(query):
    assert tokenize_query(query) == []


# --- Mots vides ---


def test_remove_stopwords_fr():
    assert remove_stopwords(["le", "vampire", "et", "la", "nuit"], "fr") == ["vampire", "nuit"]


def test_remove_stopwords_en():
    assert remove_stopwords(["the", "doctor", "and", "the", "hospital"], "en") == ["doctor", "hospital"]


def test_remove_stopwords_insensible_aux_accents():
    assert remove_stopwords(["ete", "été", "plage"], "fr") == ["plage"]


def test_normalize_query():
    assert normalize_query("Un tueur, dans la ville de Miami", "fr") == ["tueur", "ville", "miami"]


def test_normalize_query_que_des_mots_vides():
    assert normalize_query("the and of", "en") == []


# --- Détection de la langue ---


def test_detect_query_language_fr():
    assert detect_query_language("un tueur en série dans la ville et la police le cherche") == "fr"


def test_detect_query_language_en():
    assert detect_query_language("a serial killer in the city and the police are looking for him") == "en"


def test_detect_query_language_vide():
    assert detect_query_language("", default="fr") == "fr"


# --- Extrait de sous-titres ---


def test_extract_excerpt_autour_du_mot():
    text = "un deux trois quatre vampire cinq six sept"
    assert extract_excerpt(text, ["vampire"], context_words=2) == "… trois quatre vampire cinq six …"


def test_extract_excerpt_sans_accents():
    assert extract_excerpt("il a vu la trinité hier", ["trinite"], context_words=1) == "… la trinité hier"


def test_extract_excerpt_mot_absent():
    assert extract_excerpt("un deux trois", ["vampire"]) is None


def test_extract_excerpt_mot_entier():
    assert extract_excerpt("vampires partout", ["vampire"]) is None


# --- Lemmatisation ---


def test_query_keyword_forms_contient_mots_et_lemmes():
    from src.search_engine.query_processing import query_keyword_forms

    assert query_keyword_forms(["Vampires", "épées"]) >= {"vampires", "vampire", "epees"}


def test_lemmatize_word_sans_wordnet(monkeypatch):
    from src.search_engine import query_processing

    monkeypatch.setattr(query_processing, "get_lemmatizer", lambda: None)
    assert query_processing.lemmatize_word("vampires") == "vampires"
