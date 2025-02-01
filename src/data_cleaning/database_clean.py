import fonctions_utiles_4
import sqlite3

bdd_path = '../../data/subtitleData.db'

try:
    conn = sqlite3.connect(bdd_path)
    cursor = conn.cursor()

    cursor.execute("SELECT serie_id, serie_name, serie_sub_fr, serie_sub_en FROM series;")
    rows = cursor.fetchall()

    for row in rows:
        serie_id, serie_name, serie_sub_fr, serie_sub_en = row
        print(f"Processing series: {serie_name}")
        
        # Apply the processing function to clean the paragraphs
        cleaned_text_fr = fonctions_utiles_4.nettoyer_texte(serie_sub_fr, "fr")
        cleaned_text_en = fonctions_utiles_4.nettoyer_texte(serie_sub_en, "en")

        lemmatized_text_fr = fonctions_utiles_4.lemmatize_text(cleaned_text_fr)
        lemmatized_text_en = fonctions_utiles_4.lemmatize_text(cleaned_text_en)
        
        # Update the table with the cleaned text
        cursor.execute(
            "UPDATE series SET serie_sub_fr = ?, serie_sub_en = ? WHERE serie_id = ?",
            (lemmatized_text_fr, lemmatized_text_en, serie_id)
        )

    conn.commit()
except sqlite3.Error as e:
    print(f"An error occurred: {e}")
finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()
