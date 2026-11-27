import search_engine_functions


def main():
    db_path = "../../data/subtitleData.db"
    query = input("Enter keywords: ")

    top_3_results = search_engine_functions.search_series(
        query, db_path, "serie_nom", "serie_kw_fr", "../../data/embeddings_keywords_fr"
    )

    print("Top 3 search results:")
    for result in top_3_results:
        print(f"Series: {result.serie} | Relevance score: {result.score:.2f} | Keywords: {', '.join(result.keywords)}")


if __name__ == "__main__":
    main()
