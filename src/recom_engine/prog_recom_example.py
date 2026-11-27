import logging

import prog_recom

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    db_path = "../../data/subtitleData.db"
    name_column = "serie_nom"
    subtitle_column = "serie_sub_fr"
    index_path = "../../data/embeddings_keywords_fr"
    top_n = 10

    try:
        recommendations = prog_recom.recommend_related_series(
            db_path, name_column, subtitle_column, index_path, top_n, user_id="default"
        )
        print("Top recommendations:")
        for series_name, score in recommendations:
            print(f"Series: {series_name} | Score: {score:.2f}")
    except Exception as e:
        logger.error("An error occurred during recommendation: %s", e)
