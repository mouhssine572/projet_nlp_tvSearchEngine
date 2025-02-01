import prog_recom

if __name__ == "__main__":
    db_path = '../../data/subtitleData.db'
    name_column = 'serie_nom'
    subtitle_column = 'serie_sub_fr'
    pkl_path = '../precomputed_embeddings_fr.plk'
    top_n = 10

    try:
        recommendations = prog_recom.recommend_related_series(db_path, name_column, subtitle_column, pkl_path, top_n)
        print("Top recommendations:")
        for series_name, score in recommendations:
            print(f"Series: {series_name} | Score: {score:.2f}")
    except Exception as e:
        print(f"An error occurred during recommendation: {e}")
