import os
import zipfile

def unzip_all_folder(folder_path):
    """
    Cette fonction extrait les fichier zippé dans le dossier situé dans folder_path. On l'utilise pour decompresser les fichiers srt 
    compréssé dans chaque dossier serie.
    La fonction unzip_all_in_folder renvoie une liste des fichiers qui n'ont pas été dézipé.
    """
    badzipFile =[]
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(".zip"):
                zip_path = os.path.join(root, file)
                try:
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        zip_ref.extractall(root)
                except zipfile.BadZipFile: #Parfois l'extraction va echouer pour des raison d'encodage du fichier
                    print(f"Erreur: {zip_path} n'est pas un fichier zip valide. Ignoré.")
                    badzipFile.append(file)
    return badzipFile

def delete_txt_files(folder_path):
    """
    Cette fonction supprime tous les fichiers texte (.txt, .text) dans le dossier spécifié et ses sous-dossiers.
    """
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith((".txt", ".text")):  # Utiliser un tuple pour plusieurs extensions
                file_path = os.path.join(root, file)  # Construire le chemin complet du fichier
                os.remove(file_path)  # Supprimer le fichier
                print(f"Le fichier {file_path} a été supprimé.")
