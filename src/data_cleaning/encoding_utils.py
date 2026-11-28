"""Détection de l'encodage des fichiers de sous-titres."""

from charset_normalizer import detect

from src.utile import StrPath

DEFAULT_ENCODING = "utf-8"


def detect_encoding(file_path: StrPath) -> str:
    """Détecte l'encodage du fichier (utf-8 si charset_normalizer n'en trouve aucun, ex. fichier vide)."""
    with open(file_path, "rb") as f:
        result = detect(f.read())
    return result["encoding"] or DEFAULT_ENCODING
