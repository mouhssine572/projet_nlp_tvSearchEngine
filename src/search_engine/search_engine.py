import search_engine_functions

def main():
    db_path = '../../data/subtitleData.db'
    query = input("Enter keywords: ")
    
    top_3_results = search_engine_functions.search_series(query, db_path, 'serie_nom', 'serie_kw_fr', '../precomputed_embeddings_fr.pkl')

    print("Top 3 search results:")
    for series_name, score in top_3_results:
        print(f"Series: {series_name} | Relevance score: {score:.2f}")

if __name__ == "__main__":
    main()
