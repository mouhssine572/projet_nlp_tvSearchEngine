"""Suppression des mots vides et lemmatisation des sous-titres (ressources NLTK chargées à la demande)."""

from functools import cache

import nltk
from langdetect import LangDetectException, detect
from nltk import pos_tag, word_tokenize
from nltk.corpus import stopwords, wordnet
from nltk.stem import WordNetLemmatizer

# Ressources NLTK nécessaires (les noms en *_tab / *_eng sont ceux des versions récentes de NLTK)
NLTK_RESOURCES = {
    "corpora/stopwords": "stopwords",
    "corpora/wordnet": "wordnet",
    "corpora/omw-1.4": "omw-1.4",
    "taggers/averaged_perceptron_tagger_eng": "averaged_perceptron_tagger_eng",
    "tokenizers/punkt_tab": "punkt_tab",
}

STOPWORDS_CORPUS = {"fr": "french", "en": "english"}


def ensure_nltk_resources() -> None:
    """Télécharge les ressources NLTK manquantes (une seule fois : elles sont ensuite gardées sur le disque)."""
    for path, package in NLTK_RESOURCES.items():
        try:
            nltk.data.find(path)
        except LookupError:
            nltk.download(package, quiet=True)


@cache
def get_stopwords(language: str) -> frozenset[str]:
    """Mots vides NLTK de la langue ('fr' ou 'en') ; ensemble vide pour une autre langue."""
    if language not in STOPWORDS_CORPUS:
        return frozenset()
    return frozenset(stopwords.words(STOPWORDS_CORPUS[language]))


@cache
def get_lemmatizer() -> WordNetLemmatizer:
    return WordNetLemmatizer()


def detect_language(text: str) -> str:
    """Code de la langue détectée par langdetect ('fr', 'en'…), ou 'unknown' si la détection échoue."""
    try:
        return detect(text)
    except LangDetectException:
        return "unknown"


def clean_text(text: str | None, language: str) -> str:
    """Retire du texte les mots vides de la langue ('fr' ou 'en'). Les autres langues ne sont pas filtrées."""
    stop_words = get_stopwords(language)
    return " ".join(word for word in (text or "").split() if word.lower() not in stop_words)


def get_wordnet_pos(treebank_tag: str) -> str | None:
    """Convertit une étiquette grammaticale NLTK (Penn Treebank) en catégorie WordNet."""
    if treebank_tag.startswith("J"):  # Adjective
        return wordnet.ADJ
    elif treebank_tag.startswith("V"):  # Verb
        return wordnet.VERB
    elif treebank_tag.startswith("N"):  # Noun
        return wordnet.NOUN
    elif treebank_tag.startswith("R"):  # Adverb
        return wordnet.ADV
    else:
        return None


def lemmatize_text(text: str) -> str:
    """Lemmatise chaque mot du texte selon sa catégorie grammaticale (nom par défaut)."""
    lemmatizer = get_lemmatizer()
    pos_tags = pos_tag(word_tokenize(text))
    return " ".join(lemmatizer.lemmatize(word, pos=get_wordnet_pos(tag) or wordnet.NOUN) for word, tag in pos_tags)
