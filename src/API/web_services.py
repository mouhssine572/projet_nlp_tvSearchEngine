import sys
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware 
from typing import Literal
from pydantic import BaseModel, Field
sys.path.append(os.path.abspath("../search_engine"))
from search_engine_functions import search_series
sys.path.append(os.path.abspath("../recom_engine"))
from prog_recom import recommend_related_series
from noterSerie import rate_series, fetch_rated_series
sys.path.append(os.path.abspath(".."))
from utile import print_all_series_names
sys.path.append(os.path.abspath("../../data"))

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SearchRequest(BaseModel):
    query: str
    lang: Literal["fr", "en"]

class RateSeriesRequest(BaseModel):
    serie_name: str
    rating: int = Field(ge=1, le=10)

@app.get("/series-names")
def get_series_names():
    """
    Endpoint to fetch all series names for the dropdown.
    """
    try:
        db_path = '../../data/subtitleData.db'
        series_names = print_all_series_names(db_path)
        return {"series": series_names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching series names: {e}")

@app.post("/search")
async def search_series_endpoint(request: SearchRequest):
    """
    Endpoint to search for series based on keywords.
    """
    try:
        db_path = '../../data/subtitleData.db'

        if request.lang == "fr":
            keyword_column = 'serie_kw_fr'
            embeddings_path = '../precomputed_embeddings_fr.plk'
        elif request.lang == "en":
            keyword_column = 'serie_kw_en'
            embeddings_path = '../precomputed_embeddings_en.plk'
            
        results = await search_series(request.query, db_path, 'serie_nom', keyword_column, embeddings_path)

        formatted_results = [{"serie": result[0], "score": result[1]} for result in results]

        return {"results": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/recommend")
def recommend_series(top_n: int = 10):
    try:
        db_path = '../../data/subtitleData.db'
        name_column = 'serie_nom'
        subtitle_column = 'serie_kw_en'
        pkl_path = '../precomputed_embeddings_en.plk'  # we use only the English version for the recommendations
        recommendations = recommend_related_series(db_path, name_column, subtitle_column, pkl_path, top_n=top_n)
        
        series_names = [rec[0] for rec in recommendations]
        return {"recommendations": series_names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/rate")
def rate_a_series(request: RateSeriesRequest):
    """
    Endpoint to rate a series.
    """
    try:
        db_path = '../../data/subtitleData.db'
        rate_series(request.serie_name, request.rating, db_path)
        return {"message": f"Successfully rated '{request.serie_name}' with a score of {request.rating}."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while rating the series: {e}")

@app.get("/rated-series")
def get_rated_series():
    """
    Endpoint to fetch all rated series.
    """
    try:
        db_path = '../../data/subtitleData.db'
        rated_series = fetch_rated_series(db_path)  
        
        formatted_results = [{"serie": name, "rating": rating} for name, rating in rated_series.items()]
        return {"rated_series": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while fetching rated series: {e}")

print(f"FastAPI is running in directory: {os.getcwd()}")