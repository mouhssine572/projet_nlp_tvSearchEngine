import logging
import os
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.config import (
    DB_PATH,
    EMBEDDINGS_PATHS,
    FRONTEND_DIR,
    IMAGES_DIR,
    INDEX_METHOD,
    MAX_PAGE_SIZE,
    PAGE_SIZE,
    SEARCH_KEYWORD_BONUS,
    SEARCH_TOP_N,
)
from src.recom_engine.prog_recom import recommend_related_series
from src.recom_engine.series_rating import (
    count_rated_series,
    delete_rating,
    ensure_rating_tables,
    fetch_rated_series,
    rate_series,
)
from src.search_engine.indexing import check_index_method, get_index_path, load_or_create_index
from src.search_engine.query_processing import detect_query_language
from src.search_engine.search_engine_functions import search_series
from src.utile import count_series, fetch_series_names, load_or_create_embeddings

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
    ensure_rating_tables(DB_PATH)  # creates the rating tables and migrates the old ratings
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


# Identifiant d'un utilisateur : lettres, chiffres, '.', '_' ou '-'
USER_ID_PATTERN = r"^[A-Za-z0-9._-]{1,50}$"
UserId = Annotated[str, Query(pattern=USER_ID_PATTERN, description="identifiant de l'utilisateur")]
Page = Annotated[int, Query(ge=1, description="numéro de la page (à partir de 1)")]
PageSize = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE, description="nombre d'éléments par page")]


class SearchRequest(BaseModel):
    query: str
    lang: Literal["fr", "en", "auto"] = "auto"  # "auto" : langue détectée à partir de la requête
    top_n: int = Field(SEARCH_TOP_N, ge=1, le=20)
    keyword_bonus: float = Field(SEARCH_KEYWORD_BONUS, ge=0, le=1)


class RateSeriesRequest(BaseModel):
    user_id: str = Field(pattern=USER_ID_PATTERN)
    serie_name: str
    rating: int = Field(ge=1, le=10)


def pagination(page: int, page_size: int, total: int) -> dict:
    """Informations de pagination renvoyées avec chaque liste."""
    return {"page": page, "page_size": page_size, "total": total, "pages": (total + page_size - 1) // page_size}


@app.get("/series-names")
def get_series_names(page: Page = 1, page_size: PageSize = PAGE_SIZE):
    """
    Endpoint to fetch the series names, sorted by name and paginated.
    """
    try:
        series_names = fetch_series_names(DB_PATH, limit=page_size, offset=(page - 1) * page_size)
        return {"series": series_names, **pagination(page, page_size, count_series(DB_PATH))}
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
            {
                "serie": result.serie,
                "score": result.score,
                "keywords": result.keywords,
                "excerpt": result.excerpt,
                "year": result.year,
                "genre": result.genre,
            }
            for result in results
        ]

        return {"lang": lang, "results": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/recommend")
def recommend_series(user_id: UserId, top_n: Annotated[int, Query(ge=1, le=50)] = 10):
    """
    Endpoint to recommend series to a user, based on the series they rated well.
    """
    try:
        name_column = "serie_nom"
        subtitle_column = "serie_kw_en"
        index_path = EMBEDDINGS_PATHS["en"]  # we use only the English version for the recommendations
        embeddings, rows = EMBEDDINGS["en"]
        recommendations = recommend_related_series(
            DB_PATH,
            name_column,
            subtitle_column,
            index_path,
            top_n=top_n,
            embeddings=embeddings,
            rows=rows,
            user_id=user_id,
        )

        series_names = [rec[0] for rec in recommendations]
        return {"user_id": user_id, "recommendations": series_names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/rate")
def rate_a_series(request: RateSeriesRequest):
    """
    Endpoint to rate a series (a new rating replaces the previous one of the user).
    """
    try:
        rate_series(request.serie_name, request.rating, DB_PATH, request.user_id)
        return {"message": f"Successfully rated '{request.serie_name}' with a score of {request.rating}."}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while rating the series: {e}") from e


@app.delete("/rated-series/{serie_name}")
def delete_a_rating(serie_name: str, user_id: UserId):
    """
    Endpoint to delete the rating of a series by a user.
    """
    try:
        delete_rating(serie_name, DB_PATH, user_id)
        return {"message": f"Rating of '{serie_name}' deleted."}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while deleting the rating: {e}") from e


@app.get("/rated-series")
def get_rated_series(user_id: UserId, page: Page = 1, page_size: PageSize = PAGE_SIZE):
    """
    Endpoint to fetch the series rated by a user, sorted by name and paginated.
    """
    try:
        rated_series = fetch_rated_series(DB_PATH, user_id, limit=page_size, offset=(page - 1) * page_size)
        formatted_results = [{"serie": name, "rating": rating} for name, rating in rated_series.items()]
        total = count_rated_series(DB_PATH, user_id)
        return {"user_id": user_id, "rated_series": formatted_results, **pagination(page, page_size, total)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while fetching rated series: {e}") from e


# Web interface and series posters, mounted after the API routes so that the routes keep priority
app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True, check_dir=False), name="frontend")
