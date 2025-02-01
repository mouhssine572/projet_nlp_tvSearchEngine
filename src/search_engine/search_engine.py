import txtai
import sqlite3
import search_engine_functions
import asyncio

async def main():
    db_path = '../../data/subtitleData.db'
    query = input("Enter keywords: ")
    
    # Wait for the asynchronous function to return the result
    top_3_results = await search_engine_functions.search_series(query, db_path, 'serie_name', 'serie_kw_fr', '../precomputed_embeddings_fr.plk')

    print("Top 3 search results:")
    for series_name, score in top_3_results:
        print(f"Series: {series_name} | Relevance score: {score:.2f}")

# Run the asynchronous function
if __name__ == "__main__":
    asyncio.run(main())
