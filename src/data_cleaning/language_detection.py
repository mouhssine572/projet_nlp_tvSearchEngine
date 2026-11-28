"""Détection de la langue d'un fichier de sous-titres (seule implémentation du projet)."""

import argparse
import logging
import os

from langdetect import DetectorFactory, LangDetectException, detect_langs
from langdetect.language import Language

from src.data_cleaning.encoding_utils import detect_encoding
from src.utile import StrPath

logger = logging.getLogger(__name__)

# Rend langdetect déterministe (sinon deux appels identiques peuvent différer)
DetectorFactory.seed = 0


def detect_text_language(text: str) -> tuple[str, list[Language]]:
    """
    Renvoie le code de la langue principale du texte ('fr', 'en'…) et la liste des langues possibles
    avec leur probabilité. Lève ValueError si la langue ne peut pas être détectée (texte vide…).
    """
    try:
        possible_languages = detect_langs(text)
    except LangDetectException as e:
        raise ValueError(f"Language detection failed: {e}") from e
    return possible_languages[0].lang, possible_languages


def detect_file_language(file_path: StrPath, encoding: str | None = None) -> tuple[str, list[Language]]:
    """
    Lit le fichier (avec l'encodage donné, ou détecté s'il est absent) et détecte sa langue.
    Lève FileNotFoundError si le fichier n'existe pas, ValueError si la langue ne peut pas être détectée.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The specified file does not exist: {file_path}")

    encoding = encoding or detect_encoding(file_path)
    logger.debug("Detected encoding of %s: %s", file_path, encoding)
    with open(file_path, encoding=encoding) as file:
        return detect_text_language(file.read())


def main() -> None:
    parser = argparse.ArgumentParser(description="Détecte la langue d'un fichier de sous-titres.")
    parser.add_argument("file", help="chemin du fichier")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    detected_language, possible_languages = detect_file_language(args.file)
    logger.info("Detected language: %s", detected_language)
    logger.info("Possible languages with scores: %s", ", ".join(str(lang) for lang in possible_languages))


if __name__ == "__main__":
    main()
