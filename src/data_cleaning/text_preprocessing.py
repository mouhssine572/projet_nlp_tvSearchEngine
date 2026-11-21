import nltk
from nltk.corpus import stopwords, wordnet
import sqlite3
from langdetect import detect
from nltk.stem import WordNetLemmatizer
from nltk import pos_tag, word_tokenize

nltk.download('stopwords')

stop_words_english = set(stopwords.words('english'))
stop_words_french = set(stopwords.words('french'))

# Necessary resources
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)  # For multilingual data (optional)
nltk.download('averaged_perceptron_tagger', quiet=True)  # For POS tagging
nltk.download('punkt', quiet=True)  # For tokenization

# Initialize the lemmatizer
lemmatizer = WordNetLemmatizer()

def detect_language(text):
    """
    Returns the language code detected by langdetect (e.g. 'fr', 'en'), or 'unknown' if
    detection fails.
    """
    try:
        # Detect the language of the text
        language = detect(text)
        return language
    except:
        # If detection fails, return 'unknown'
        return 'unknown'

def clean_text(text, language):
    """
    Removes the stopwords of the given language ('fr' or 'en') from the text.
    For any other language, the text is returned without filtering.
    """
    # Split the text into words
    words = text.split()
    
    # Choose stopwords based on the language
    if language == 'en':
        stop_words = stop_words_english
    elif language == 'fr':
        stop_words = stop_words_french
    else:
        stop_words = set()  # If the language is not specified, do not filter stopwords

    # Filter words by removing stopwords
    cleaned_words = [word for word in words if word.lower() not in stop_words]

    # Join the cleaned words to reform the text
    return ' '.join(cleaned_words)

def get_wordnet_pos(treebank_tag):
    """
    Map NLTK POS tags to WordNet.
    """
    if treebank_tag.startswith('J'):  # Adjective
        return wordnet.ADJ
    elif treebank_tag.startswith('V'):  # Verb
        return wordnet.VERB
    elif treebank_tag.startswith('N'):  # Noun
        return wordnet.NOUN
    elif treebank_tag.startswith('R'):  # Adverb
        return wordnet.ADV
    else:
        return None

def lemmatize_text(text):
    """
    Lemmatize the entire given text.
    
    :param text: A string containing the sentence to lemmatize.
    :return: A string with lemmatized words.
    """
    # Tokenize the text
    words = word_tokenize(text)
    
    # Tag each word with its grammatical tag
    pos_tags = pos_tag(words)
    
    # Lemmatize each word based on its tag
    lemmatized_words = [
        lemmatizer.lemmatize(word, pos=get_wordnet_pos(tag) or wordnet.NOUN)
        for word, tag in pos_tags
    ]
    
    # Join the words to form a sentence
    return ' '.join(lemmatized_words)

