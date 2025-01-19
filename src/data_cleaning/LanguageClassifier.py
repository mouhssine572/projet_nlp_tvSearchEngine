from langdetect import detect, detect_langs
import os
import chardet

def detect_encoding(file_path):
    with open(file_path, 'rb') as f:
        raw_data = f.read()
        result = chardet.detect(raw_data)
        return result['encoding']

def detect_file_language(file_path):
    """
    Lit un fichier à partir d'un chemin donné et détecte sa langue.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Le fichier spécifié n'existe pas : {file_path}")

    try:
        # Détecter l'encodage
        encoding = detect_encoding(file_path)
        print(f"Encodage détecté : {encoding}")

        # Lire le contenu du fichier avec l'encodage détecté
        with open(file_path, 'r', encoding=encoding) as file:
            content = file.read()

        # Détecter la langue principale
        detected_language = detect(content)

        # Détecter les langues probables avec leur score
        possible_languages = detect_langs(content)

        return detected_language, possible_languages

    except Exception as e:
        raise RuntimeError(f"Une erreur s'est produite lors de la lecture ou de la détection : {e}")


file_path = "C:\\Users\\Etudiant\\Documents\\GitHub\\SAE_S5\\data\\sous-titres\\bionicwoman\\Bionic.Woman.102.xor.VF.srt"


try:
    detected_language, possible_languages = detect_file_language(file_path)
    print(f"Langue détectée : {detected_language}")
    print("Langues possibles avec scores :")
    for lang in possible_languages:
        print(f"  {lang}")
except Exception as e:
    print(e)
