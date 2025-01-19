import fonctions_utiles_1
import fonctions_utiles_2
import fonctions_utiles_3

#Etape 1 : Extraire les fichiers zippés
folder_path = "./data/sous-titres" 
bad_zip_files = fonctions_utiles_2.unzip_all_folder(folder_path)

# Afficher les fichiers ZIP qui n'ont pas pu être décompressés
if bad_zip_files:
    print("\nLes fichiers suivants n'ont pas pu être décompressés :")
    for bad_file in bad_zip_files:
        print(bad_file)
else:
    print("\nTous les fichiers ZIP ont été décompressés avec succès.")

# Etape 2 : Regrouper les sous-titres dans des fichiers textes (cela prend beaucoup de temps)
subtitles_path = '../../data/sous-titres'
fonctions_utiles_1.regrouper_sous_titres_par_serie(subtitles_path)

# Etape 3: Creation de la base de données 
bdd_path = '../../data/subtitleData.db'
fonctions_utiles_3.creationBDD(bdd_path)

# Etape 4 : Insertion des données depuis les fichies des textes dans la base de données
fonctions_utiles_3.insertionBDD(bdd_path, subtitles_path)