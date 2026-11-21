import logging
import os
import re
import pysrt
from charset_normalizer import detect
from encoding_utils import detect_encoding

logger = logging.getLogger(__name__)

def detect_file_language(file_path, encoding):
    """
    Reads the file at file_path with the given encoding and returns the charset_normalizer
    detection result, whose 'language' key holds the detected language.
    Raises FileNotFoundError if the file does not exist.
    """
    # Check if the file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The specified file does not exist: {file_path}")

    try:
        # Open the file and read its content as bytes
        with open(file_path, encoding=encoding) as file:
            content = file.read()

        # Convert the string to bytes before detecting the language
        content_bytes = content.encode(encoding)

        # Detect the main language of the content
        detected_language = detect(content_bytes)

        return detected_language

    except Exception as e:
        # Handle any error that may occur during reading or detection
        raise RuntimeError(f"An error occurred during reading or detection: {e}")

def clean_text(text):
    """
    Lowercases the text and removes HTML tags, parentheses, non-alphabetic characters
    (accented letters and apostrophes are kept) and redundant whitespace.
    """
    text = text.lower()  # Convert to lowercase
    text = re.sub(r'<.*?>', '', text)  # Remove HTML tags
    text = re.sub(r'[()]', '', text)  # Remove parentheses
    # Keep letters, spaces, apostrophes, and accented letters
    text = re.sub(r"[^a-zA-Z\s'éèêëàâäôöùûüçœæ]", '', text)
    text = re.sub(r'\s+', ' ', text).strip()  # Remove multiple spaces
    return text

def clean_subtitles(file_path):
    """
    Loads the .srt file at file_path, cleans each subtitle with clean_text and returns
    them joined into a single string.
    """
    # Load subtitles with detected encoding
    encoding = detect_encoding(file_path)
    subs = pysrt.open(file_path, encoding=encoding)
    all_text = []
    
    for sub in subs:
        # Clean the raw text (if necessary, according to your `clean_text` function)
        cleaned_text = clean_text(sub.text)
        
        # Add the cleaned text directly to the list
        all_text.append(cleaned_text)
    
    # Combine all cleaned subtitles
    full_cleaned_text = ' '.join(all_text)
    return full_cleaned_text

def create_text_file(file_path, content):
    """
    Writes content to file_path in UTF-8. Errors are logged instead of raised.
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(content)
        logger.info("File successfully created: %s", file_path)
    except Exception as e:
        logger.error("Error creating the file %s: %s", file_path, e)

def create_subtitles_file(folder_path, file_name, content):
    """
    Writes content to folder_path/file_name in UTF-8, creating the folder if needed.
    Returns the path of the created file, or None if the writing failed.
    """
    # Check if the folder exists, otherwise create it
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    # Full path of the text file
    file_path = os.path.join(folder_path, file_name)

    # Create and write to the file
    try:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(content)
        logger.info("File successfully created: %s", file_path)
        return file_path
    except Exception as e:
        logger.error("Error creating the file %s: %s", file_path, e)
        return None

def group_subtitles_by_series(folder_path):
    """
    For each series folder in folder_path, cleans every .srt file and groups them by language
    into subtitles_fr.txt and subtitles_en.txt. Files that cannot be processed are skipped.
    """
    ignored_files = 0  # Counter for ignored files

    for series_folder in os.listdir(folder_path):
        series_path = os.path.join(folder_path, series_folder)

        # Check that it's a folder
        if os.path.isdir(series_path):
            logger.info("Processing series: %s", series_folder)
            corpus_fr = "fr: "      # Corpus of French subtitles for this series
            corpus_en = "en: "      # Corpus of English subtitles for this series

            # Traverse each file in the series folder
            for filename in os.listdir(series_path):
                file_path = os.path.join(series_path, filename)

                # Check that it's an .srt subtitle file
                if os.path.isfile(file_path) and filename.endswith(".srt"):
                    logger.info("Processing file: %s", filename)
                    try:
                        encoding = detect_encoding(file_path)
                        file_language = detect_file_language(file_path, encoding)
                        
                        # Clean the file content
                        cleaned_content = clean_subtitles(file_path)
                        
                        # Add the cleaned content to the corresponding corpus
                        if (file_language['language'] == "French"):
                            corpus_fr += cleaned_content + "\n\n"
                        elif (file_language['language'] == "English"):
                            corpus_en += cleaned_content + "\n\n"

                    except Exception as e:
                        logger.warning("Error processing file %s: %s", filename, e)
                        ignored_files += 1  # Increment the counter of ignored files
                        continue  # Ignore the file and move to the next one

            # Create a grouped file for the series
            if corpus_fr:  # If content was added
                create_subtitles_file(series_path, "subtitles_fr.txt", corpus_fr)
            if corpus_en:
                create_subtitles_file(series_path, "subtitles_en.txt", corpus_en)
    
    logger.info("Subtitles have been grouped for each series. %d file(s) were ignored.", ignored_files)


