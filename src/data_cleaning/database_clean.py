import fonctions_utiles_4
import sqlite3


bdd_path = '../../data/subtitleData.db'
conn = sqlite3.connect(bdd_path)

cursor = conn.cursor()

cursor.execute("SELECT serie_id, serie_nom, serie_sub_fr, serie_sub_en FROM series;")
rows = cursor.fetchall()

for row in rows:
    serie_id, serie_nom, serie_sub_fr, serie_sub_en = row
    print(f"Traitement de la serie : {serie_nom}")
    
    # Appliquer la fonction de traitement pour nettoyer les paragraphes
    texte_nettoye_fr = fonctions_utiles_4.nettoyer_texte(serie_sub_fr, "fr")
    texte_nettoye_en = fonctions_utiles_4.nettoyer_texte(serie_sub_en, "en")

    test_lemmatize_fr = fonctions_utiles_4.lemmatize_text(texte_nettoye_fr)
    test_lemmatize_en = fonctions_utiles_4.lemmatize_text(texte_nettoye_en)
    
    # Mettre à jour la table avec le texte nettoyé
    cursor.execute(
    "UPDATE series SET serie_sub_fr = ?, serie_sub_en = ? WHERE serie_id = ?",
    (test_lemmatize_fr, test_lemmatize_en, serie_id)
)

conn.commit()
conn.close()
