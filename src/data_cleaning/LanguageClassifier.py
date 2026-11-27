import logging
import os
import sys

from encoding_utils import detect_encoding
from langdetect import detect, detect_langs

logger = logging.getLogger(__name__)


def detect_file_language(file_path):
    """
    Reads a file from a given path and detects its language.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The specified file does not exist: {file_path}")

    try:
        # Detect encoding
        encoding = detect_encoding(file_path)
        logger.debug("Detected encoding: %s", encoding)

        # Read the file content with the detected encoding
        with open(file_path, encoding=encoding) as file:
            content = file.read()

        # Detect the main language
        detected_language = detect(content)

        # Detect possible languages with their scores
        possible_languages = detect_langs(content)

        return detected_language, possible_languages

    except Exception as e:
        raise RuntimeError(f"An error occurred during reading or detection: {e}") from e


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python LanguageClassifier.py <subtitle_file>")

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        detected_language, possible_languages = detect_file_language(sys.argv[1])
        logger.info("Detected language: %s", detected_language)
        logger.info("Possible languages with scores: %s", ", ".join(str(lang) for lang in possible_languages))
    except Exception as e:
        logger.error(e)
