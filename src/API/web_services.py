import logging
import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.config import DB_PATH, EMBEDDINGS_PATHS, INDEX_METHOD, SEARCH_KEYWORD_BONUS, SEARCH_TOP_N
from src.recom_engine.prog_recom import recommend_related_series
from src.recom_engine.series_rating import fetch_rated_series, rate_series
from src.search_engine.indexing import check_index_method, get_index_path, load_or_create_index
from src.search_engine.query_processing import detect_query_language
from src.search_engine.search_engine_functions import search_series
from src.utile import load_or_create_embeddings, print_all_series_names

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# Embeddings (and their rows) per language, loaded once when the API starts:
# EMBEDDINGS is the keyword index (used by the recommendations), SEARCH_INDEX the index chosen for the search
EMBEDDINGS = {}
SEARCH_INDEX = {}


@asynccontextmanager
async def lifespan(app):
    logger.info("FastAPI is running in directory: %s", os.getcwd())
    method = check_index_method(INDEX_METHOD)
    logger.info("Search index method: %s", method)
    for lang, index_path in EMBEDDINGS_PATHS.items():
        EMBEDDINGS[lang] = load_or_create_embeddings(DB_PATH, "serie_nom", f"serie_kw_{lang}", index_path)
        SEARCH_INDEX[lang] = EMBEDDINGS[lang] if method == "keywords" else load_or_create_index(DB_PATH, lang, method)
    yield
    EMBEDDINGS.clear()
    SEARCH_INDEX.clear()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str
    lang: Literal["fr", "en", "auto"] = "auto"  # "auto" : langue détectée à partir de la requête
    top_n: int = Field(SEARCH_TOP_N, ge=1, le=20)
    keyword_bonus: float = Field(SEARCH_KEYWORD_BONUS, ge=0, le=1)


class RateSeriesRequest(BaseModel):
    serie_name: str
    rating: int = Field(ge=1, le=10)


@app.get("/series-names")
def get_series_names():
    """
    Endpoint to fetch all series names for the dropdown.
    """
    try:
        db_path = DB_PATH
        series_names = print_all_series_names(db_path)
        return {"series": series_names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching series names: {e}") from e


@app.post("/search")
def search_series_endpoint(request: SearchRequest):
    """
    Endpoint to search for series based on keywords.
    """
    try:
        db_path = DB_PATH
        lang = detect_query_language(request.query) if request.lang == "auto" else request.lang

        keyword_column = f"serie_kw_{lang}"
        embeddings_path = get_index_path(lang, INDEX_METHOD)

        embeddings, rows = SEARCH_INDEX[lang]
        results = search_series(
            request.query,
            db_path,
            "serie_nom",
            keyword_column,
            embeddings_path,
            embeddings,
            rows,
            lang=lang,
            top_n=request.top_n,
            keyword_bonus=request.keyword_bonus,
            excerpt_column=f"serie_sub_{lang}",
        )

        formatted_results = [
            {"serie": result.serie, "score": result.score, "keywords": result.keywords, "excerpt": result.excerpt}
            for result in results
        ]

        return {"lang": lang, "results": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/recommend")
def recommend_series(top_n: int = 10):
    try:
        db_path = DB_PATH
        name_column = "serie_nom"
        subtitle_column = "serie_kw_en"
        index_path = EMBEDDINGS_PATHS["en"]  # we use only the English version for the recommendations
        embeddings, rows = EMBEDDINGS["en"]
        recommendations = recommend_related_series(
            db_path, name_column, subtitle_column, index_path, top_n=top_n, embeddings=embeddings, rows=rows
        )

        series_names = [rec[0] for rec in recommendations]
        return {"recommendations": series_names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/rate")
def rate_a_series(request: RateSeriesRequest):
    """
    Endpoint to rate a series.
    """
    try:
        db_path = DB_PATH
        rate_series(request.serie_name, request.rating, db_path)
        return {"message": f"Successfully rated '{request.serie_name}' with a score of {request.rating}."}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while rating the series: {e}") from e


@app.get("/rated-series")
def get_rated_series():
    """
    Endpoint to fetch all rated series.
    """
    try:
        db_path = DB_PATH
        rated_series = fetch_rated_series(db_path)

        formatted_results = [{"serie": name, "rating": rating} for name, rating in rated_series.items()]
        return {"rated_series": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while fetching rated series: {e}") from e
