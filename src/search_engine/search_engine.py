import txtai
import sqlite3
import search_engine_functions

if __name__ == "__main__":
    db_path = '../../data/subtitleData.db'
    query = input("Entrez les mots-clés : ")
    search_engine_functions.rechercher_series(query, db_path, 'serie_nom', 'serie_kw_fr')


