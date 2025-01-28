import sys
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware  # Import added here
from pydantic import BaseModel
sys.path.append(os.path.abspath("../search_engine"))
from search_engine_functions import rechercher_series  # or search_engine_fr
sys.path.append(os.path.abspath("../recom_engine"))
from prog_recom import recommend_related_series
from noterSerie import rate_series, fetch_rated_series, print_all_series_names
sys.path.append(os.path.abspath("../../data"))

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust to specific domains if needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SearchRequest(BaseModel):
    query: str
    lang : str

class RateSeriesRequest(BaseModel):
    serie_name: str
    rating: int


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
async def search_series(request: SearchRequest):
    """
    Endpoint to search for series based on keywords.
    """
    try:
        db_path = '../../data/subtitleData.db'

        if request.lang == "fr":
            keyword_column = 'serie_kw_fr'
            embeddings_path = '../search_engine/search_embeddings_fr.plk'
        elif request.lang == "en":
            keyword_column = 'serie_kw_en'
            embeddings_path = '../search_engine/search_embeddings_en.plk'
            
        # Call the search function
        results = await rechercher_series(request.query, db_path, 'serie_nom', keyword_column, embeddings_path)

        # Format results into objects with named keys
        formatted_results = [{"serie": result[0], "score": result[1]} for result in results]

        return {"results": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recommend")
def recommend_series(top_n: int = 10):

    try:
        # Fetch recommendations
        db_path = '../../data/subtitleData.db'
        recommendations = recommend_related_series(db_path, top_n=top_n)
        # Return only the series names
        series_names = [rec[0] for rec in recommendations]  # Adjust if recommendations is a list of tuples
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
        rated_series = fetch_rated_series(db_path)  # Returns a dictionary {series_name: rating}
        # Format as a list of objects for the frontend
        formatted_results = [{"serie": name, "rating": rating} for name, rating in rated_series.items()]
        return {"rated_series": formatted_results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while fetching rated series: {e}")

print(f"FastAPI is running in directory: {os.getcwd()}")