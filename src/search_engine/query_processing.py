import logging
import re
import unicodedata
from functools import cache
from typing import Literal

import nltk
from langdetect import DetectorFactory, LangDetectException, detect_langs
from nltk.stem import WordNetLemmatizer

logger = logging.getLogger(__name__)

Lang = Literal["fr", "en"]

# Rend langdetect déterministe (sinon deux appels identiques peuvent différer)
DetectorFactory.seed = 0

STOPWORDS_CORPUS = {"fr": "french", "en": "english"}

# Variantes accentuées utilisées pour retrouver un mot dans les sous-titres sans tenir compte des accents
ACCENT_VARIANTS = {
    "a": "aàâäáã",
    "c": "cç",
    "e": "eéèêë",
    "i": "iîïíì",
    "n": "nñ",
    "o": "oôöóòõ",
    "u": "uùûüú",
    "y": "yÿý",
}


def strip_accents(text: str) -> str:
    """Retire les accents d'un texte ('épée' -> 'epee')."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def normalize_word(word: str) -> str:
    """Forme comparable d'un mot : minuscules, sans accents ni espaces autour."""
    return strip_accents(word.strip().lower())


def tokenize_query(query: str) -> list[str]:
    """Met la requête en minuscules et la découpe sur les espaces et les virgules."""
    tokens = re.split(r"[\s,]+", query.lower())
    return [token.strip(".;:!?\"'()") for token in tokens if token.strip(".;:!?\"'()")]


@cache
def get_stopwords(lang: Lang) -> frozenset[str]:
    """Mots vides NLTK de la langue, sans accents (téléchargés au premier appel si besoin)."""
    try:
        words = nltk.corpus.stopwords.words(STOPWORDS_CORPUS[lang])
    except LookupError:
        nltk.download("stopwords", quiet=True)
        words = nltk.corpus.stopwords.words(STOPWORDS_CORPUS[lang])
    return frozenset(normalize_word(word) for word in words)


@cache
def get_lemmatizer() -> WordNetLemmatizer | None:
    """
    Lemmatiseur WordNet, celui utilisé pour préparer les sous-titres (WordNet est téléchargé au premier
    appel si besoin). Renvoie None si WordNet n'est pas disponible : la requête n'est alors pas lemmatisée.
    """
    lemmatizer = WordNetLemmatizer()
    try:
        lemmatizer.lemmatize("series")
    except LookupError:
        nltk.download("wordnet", quiet=True)
        try:
            lemmatizer.lemmatize("series")
        except LookupError:
            logger.warning("WordNet is not available: the query words will not be lemmatized")
            return None
    return lemmatizer


def lemmatize_word(word: str) -> str:
    """Lemme du mot ('vampires' -> 'vampire'), ou le mot lui-même si WordNet n'est pas disponible."""
    lemmatizer = get_lemmatizer()
    return lemmatizer.lemmatize(word) if lemmatizer else word


def query_keyword_forms(tokens: list[str]) -> set[str]:
    """
    Formes normalisées des mots de la requête comparées aux mots-clés des séries : chaque mot et son lemme
    (les sous-titres ont été lemmatisés avant l'extraction des mots-clés).
    """
    forms = set()
    for token in tokens:
        forms.add(normalize_word(token))
        forms.add(normalize_word(lemmatize_word(token.lower())))
    return forms


def remove_stopwords(tokens: list[str], lang: Lang) -> list[str]:
    """Retire les mots vides de la langue donnée."""
    stopwords = get_stopwords(lang)
    return [token for token in tokens if normalize_word(token) not in stopwords]


def normalize_query(query: str, lang: Lang) -> list[str]:
    """Découpe la requête et retire ses mots vides ; les accents sont conservés pour les embeddings."""
    return remove_stopwords(tokenize_query(query), lang)


def detect_query_language(query: str, default: Lang = "en") -> Lang:
    """Détecte si la requête est en français ou en anglais ; renvoie `default` en cas de doute."""
    try:
        candidates = [lang for lang in detect_langs(query) if lang.lang in STOPWORDS_CORPUS]
    except LangDetectException:
        return default
    if not candidates:
        return default
    return max(candidates, key=lambda lang: lang.prob).lang


def accent_insensitive_pattern(word: str) -> str:
    """Expression régulière qui retrouve le mot avec ou sans accents."""
    parts = []
    for char in normalize_word(word):
        variants = ACCENT_VARIANTS.get(char)
        parts.append(f"[{variants}]" if variants else re.escape(char))
    return r"\b" + "".join(parts) + r"\b"


def extract_excerpt(text: str, keywords: list[str], context_words: int = 12) -> str | None:
    """Renvoie un extrait du texte autour de la première occurrence d'un des mots-clés."""
    if not text:
        return None
    for keyword in keywords:
        if not keyword:
            continue
        match = re.search(accent_insensitive_pattern(keyword), text, re.IGNORECASE)
        if match is None:
            continue
        # Fenêtre limitée autour du mot pour ne pas découper tout le texte (plusieurs centaines de Ko)
        window = context_words * 30
        # Un mot de plus que nécessaire de chaque côté pour savoir si le texte continue
        before = text[max(0, match.start() - window) : match.start()].split()[-(context_words + 1) :]
        after = text[match.end() : match.end() + window].split()[: context_words + 1]
        prefix = "… " if len(before) > context_words else ""
        suffix = " …" if len(after) > context_words else ""
        excerpt = " ".join(before[-context_words:] + [match.group(0)] + after[:context_words])
        return f"{prefix}{excerpt}{suffix}"
    return None
