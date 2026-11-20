import os
import sys
from langdetect import detect, detect_langs
from encoding_utils import detect_encoding

def detect_file_language(file_path):
    """
    Reads a file from a given path and detects its language.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The specified file does not exist: {file_path}")

    try:
        # Detect encoding
        encoding = detect_encoding(file_path)
        print(f"Detected encoding: {encoding}")

        # Read the file content with the detected encoding
        with open(file_path, 'r', encoding=encoding) as file:
            content = file.read()

        # Detect the main language
        detected_language = detect(content)

        # Detect possible languages with their scores
        possible_languages = detect_langs(content)

        return detected_language, possible_languages

    except Exception as e:
        raise RuntimeError(f"An error occurred during reading or detection: {e}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python LanguageClassifier.py <subtitle_file>")

    try:
        detected_language, possible_languages = detect_file_language(sys.argv[1])
        print(f"Detected language: {detected_language}")
        print("Possible languages with scores:")
        for lang in possible_languages:
            print(f"  {lang}")
    except Exception as e:
        print(e)
