import fonctions_utiles_1
import sqlite3
import os

def creationBDD(bdd_path) : 
    # Création de la tables series, contenant 3 colonnes serie_id, serie_nom, serie_sub
    conn = sqlite3.connect(bdd_path)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS series (
        serie_id INTEGER PRIMARY KEY AUTOINCREMENT,                     -- Id pour chaque série
        serie_nom TEXT NOT NULL,                                        -- Nom de la série
        serie_sub_fr TEXT ,                                     -- Corpus des sous titres en français
        serie_sub_en TEXT                                   -- Corpus des sous titres en anglais
    );
    """)

    conn.close()

def insertionBDD(bdd_path, subtitles_path):
    # Connexion à la base de données
    conn = sqlite3.connect(bdd_path)
    cur = conn.cursor()

    liste_series = []  # Stocke les noms des séries pour référence future

    # Parcours des sous-dossiers
    for serie in os.listdir(subtitles_path):
        chemin_serie = os.path.join(subtitles_path, serie)

        if os.path.isdir(chemin_serie):  # Vérifie si c'est un sous-dossier
            # Parcours des fichiers dans le sous-dossier
            for fichier_sub in os.listdir(chemin_serie):
                chemin_fichier_sub = os.path.join(chemin_serie, fichier_sub)

                # Vérifie si c'est un fichier texte
                if os.path.isfile(chemin_fichier_sub) and fichier_sub.endswith('fr.txt'):
                    print(f"Traitement du fichier : {fichier_sub}")
                    fileEncoding = fonctions_utiles_1.detect_encoding(chemin_fichier_sub)
                    with open(chemin_fichier_sub, 'r', encoding=fileEncoding) as f:
                        contenu_fr = f.read()  # Lecture du contenu du fichier

                if os.path.isfile(chemin_fichier_sub) and fichier_sub.endswith('en.txt'):
                    print(f"Traitement du fichier : {fichier_sub}")
                    fileEncoding = fonctions_utiles_1.detect_encoding(chemin_fichier_sub)
                    with open(chemin_fichier_sub, 'r', encoding=fileEncoding) as f:
                        contenu_en = f.read()  # Lecture du contenu du fichier

        # Insertion du nom de la série et du contenu des sous-titres dans la table
        cur.execute("""
        INSERT INTO series (serie_nom, serie_sub_fr, serie_sub_en) VALUES (?, ?, ?);
        """, (serie, contenu_fr, contenu_en))
        
        liste_series.append(serie)

    # Validation des changements
    conn.commit()
    conn.close()

    print("Les données ont été insérées avec succès.")