import logging
import key_words_functions

language = "french"                     # "french" or "english"
subtitle_column = "serie_sub_fr"        # "serie_sub_fr" or "serie_sub_en"
keyword_column = "serie_kw_fr"          # "serie_kw_fr" or "serie_kw_en"

# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    db_path = '../../data/subtitleData.db'
    stop_words = key_words_functions.download_stopwords('french')
    key_words_functions.process_subtitles_to_keywords(
        db_path = db_path,
        stop_words = stop_words,
        subtitle_column = subtitle_column,
        keyword_column = keyword_column,
        top_k = 1000
    )
