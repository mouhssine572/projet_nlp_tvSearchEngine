import txtai
import sqlite3
import search_engine_functions
import asyncio

async def main():
    db_path = '../../data/subtitleData.db'
    query = input("Entrez les mots-clés : ")
    
    # Attendre que la fonction asynchrone retourne le résultat
    top_3_results = await search_engine_functions.rechercher_series(query, db_path, 'serie_nom', 'serie_kw_fr', '../precomputed_embeddings_fr.plk')

    print("Top 3 résultats de recherche:")
    for serie_nom, score in top_3_results:
        print(f"Série: {serie_nom} | Score de pertinence: {score:.2f}")

# Exécuter la fonction asynchrone
if __name__ == "__main__":
    asyncio.run(main())
    