import pysrt
import re
import os
from charset_normalizer import detect


# Fonction pour détecter l'encodage du fichier
def detect_encoding(file_path):
    with open(file_path, 'rb') as f:
        result = detect(f.read())
    return result['encoding']

#Fonction pour détecter la langue d'un fichier
def detect_file_language(file_path, encoding):
    # Vérifier si le fichier existe
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Le fichier spécifié n'existe pas : {file_path}")

    try:
        # Ouvrir le fichier et lire son contenu en tant que bytes
        with open(file_path, encoding=encoding) as file:
            content = file.read()

        # Convertir la chaîne de caractères en bytes avant de détecter la langue
        content_bytes = content.encode(encoding)

        # Détecter la langue principale du contenu
        detected_language = detect(content_bytes)

        return detected_language

    except Exception as e:
        # Gérer toute erreur qui pourrait survenir pendant la lecture ou la détection
        raise RuntimeError(f"Une erreur s'est produite lors de la lecture ou de la détection : {e}")

# Fonction pour nettoyer le texte de base (enlever les caractères non alphabétiques)
def clean_text(text):
    text = text.lower()  # Convertir en minuscules
    text = re.sub(r'<.*?>', '', text)  # Supprimer les balises HTML
    text = re.sub(r'[()]', '', text)  # Supprimer les parenthèses
    # Conserver les lettres, espaces, apostrophes et lettres accentuées
    text = re.sub(r"[^a-zA-Z\s'éèêëàâäôöùûüçœæ]", '', text)
    text = re.sub(r'\s+', ' ', text).strip()  # Supprimer les espaces multiples
    return text

def clean_subtitles(file_path):
    # Charger les sous-titres avec l'encodage détecté
    encoding = detect_encoding(file_path)
    subs = pysrt.open(file_path, encoding=encoding)
    all_text = []
    
    for sub in subs:
        # Nettoyer le texte brut (si nécessaire, selon votre fonction `clean_text`)
        cleaned_text = clean_text(sub.text)
        
        # Ajouter le texte nettoyé directement à la liste
        all_text.append(cleaned_text)
    
    # Combiner tous les sous-titres nettoyés
    full_cleaned_text = ' '.join(all_text)
    return full_cleaned_text

def create_text_file(file_path, content):
    try:
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(content)
        print(f"Fichier créé avec succès : {file_path}")
    except Exception as e:
        print(f"Erreur lors de la création du fichier : {e}")

def creer_fichier_subtitlesFile(folder_path, file_name, contenu):
    # Vérifie si le dossier existe, sinon le crée
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    # Chemin complet du fichier texte
    file_path = os.path.join(folder_path, file_name)

    # Création et écriture dans le fichier
    try:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(contenu)
        print(f"Fichier créé avec succès : {file_path}")
        return file_path
    except Exception as e:
        print(f"Erreur lors de la création du fichier : {e}")
        return None

def regrouper_sous_titres_par_serie(folder_path):
    fichiers_ignores = 0  # Compteur pour les fichiers ignorés

    for serie_folder in os.listdir(folder_path):
        serie_path = os.path.join(folder_path, serie_folder)

        # Vérifie que c'est un dossier
        if os.path.isdir(serie_path):
            print(f"Traitement de la série : {serie_folder}")
            corpus_fr = "fr : "      # corpus des sous_titres en fr pour cette série
            corpus_en = "en : "      # corpus des sous_titres en en pour cette série

            # Parcourt chaque fichier dans le dossier de la série
            for filename in os.listdir(serie_path):
                file_path = os.path.join(serie_path, filename)

                # Vérifie que c'est un fichier sous-titres .srt
                if os.path.isfile(file_path) and filename.endswith(".srt"):
                    print(f"Traitement du fichier : {filename}") 
                    try:
                        encoding = detect_encoding(file_path)
                        file_langue = detect_file_language(file_path, encoding)
                        
                        # Nettoie le contenu du fichier
                        contenu_nettoye = clean_subtitles(file_path)
                        
                        # Ajoute le contenu nettoyé au corpus correspondant
                        if (file_langue['language'] == "French"):
                            corpus_fr += contenu_nettoye + "\n\n"
                        elif (file_langue['language'] == "English"):
                            corpus_en += contenu_nettoye + "\n\n"

                    except Exception as e:
                        print(f"Erreur lors du traitement du fichier {filename}: {e}")
                        fichiers_ignores += 1  # Incrémente le compteur de fichiers ignorés
                        continue  # Ignorer le fichier et passer au suivant

            # Création d'un fichier regroupé pour la série
            if corpus_fr:  # Si du contenu a été ajouté
                creer_fichier_subtitlesFile(serie_path, "sous_titres_fr.txt", corpus_fr)
            if corpus_en:
                creer_fichier_subtitlesFile(serie_path, "sous_titres_en.txt", corpus_en)
    
    print(f"Les sous-titres ont été regroupés pour chaque série. {fichiers_ignores} fichier(s) ont été ignoré(s).")


