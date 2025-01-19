import nltk
from nltk.corpus import stopwords, wordnet
import sqlite3
from langdetect import detect
from nltk.stem import WordNetLemmatizer
from nltk import pos_tag, word_tokenize

nltk.download('stopwords')

stop_words_english = set(stopwords.words('english'))
stop_words_french = set(stopwords.words('french'))

# Les ressources nécessaires
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)  # Pour les données multilingues (optionnel)
nltk.download('averaged_perceptron_tagger', quiet=True)  # Pour le POS tagging
nltk.download('punkt', quiet=True)  # Pour la tokenisation

# Initialiser le lemmatizer
lemmatizer = WordNetLemmatizer()


def detecter_langue(texte):
    try:
        # Détecte la langue du texte
        langue = detect(texte)
        return langue
    except:
        # Si la détection échoue, retourner 'unknown'
        return 'unknown'

def nettoyer_texte(texte, langue):
    # Séparer le texte en mots
    mots = texte.split()
    
    # Choisir les stopwords en fonction de la langue
    if langue == 'en':
        stop_words = stop_words_english
    elif langue == 'fr':
        stop_words = stop_words_french
    else:
        stop_words = set()  # Si la langue n'est pas spécifiée, on ne filtre pas les stopwords

    # Filtrer les mots en supprimant les stopwords
    mots_nettoyes = [mot for mot in mots if mot.lower() not in stop_words]

    # Rejoindre les mots nettoyés pour reformer le texte
    return ' '.join(mots_nettoyes)


def get_wordnet_pos(treebank_tag):
    """
    Mapper les tags POS de NLTK à WordNet.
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
    Lemmatiser tout le texte donné.
    
    :param text: Une chaîne de caractères contenant la phrase à lemmatiser.
    :return: Une chaîne de caractères avec les mots lemmatisés.
    """
    # Tokeniser le texte
    words = word_tokenize(text)
    
    # Associer chaque mot à son tag grammatical
    pos_tags = pos_tag(words)
    
    # Lemmatiser chaque mot en fonction de son tag
    lemmatized_words = [
        lemmatizer.lemmatize(word, pos=get_wordnet_pos(tag) or wordnet.NOUN)
        for word, tag in pos_tags
    ]
    
    # Rejoindre les mots pour former une phrase
    return ' '.join(lemmatized_words)

