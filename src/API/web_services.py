import sys
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware  # Import added here
from pydantic import BaseModel
sys.path.append(os.path.abspath("../search_engine"))
from search_engine_en import rechercher_series  # or search_engine_fr
sys.path.append(os.path.abspath("../recom_engine"))
from prog_recom import recommend_related_series
from noterSerie import rate_series, fetch_rated_series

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

class RateSeriesRequest(BaseModel):
    serie_name: str
    rating: int

@app.post("/search")
async def search_series(request: SearchRequest):
    """
    Endpoint to search for series based on keywords.
    """
    try:
        results = await rechercher_series(request.query)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recommend")
def recommend_series(top_n: int = 10):
    """
    Endpoint to provide recommendations.
    """
    try:
        recommendations = recommend_related_series(top_n=top_n)
        return {"recommendations": recommendations}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/rate")
def rate_a_series(request: RateSeriesRequest):
    """
    Endpoint to rate a series.
    """
    try:
        rate_series(request.serie_name, request.rating)
        return {"message": f"Successfully rated '{request.serie_name}' with a score of {request.rating}."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while rating the series: {e}")

@app.get("/rated-series")
def get_rated_series():
    """
    Endpoint to fetch all rated series.
    """
    try:
        rated_series = fetch_rated_series()
        return {"rated_series": list(rated_series)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error while fetching rated series: {e}")

print(f"FastAPI is running in directory: {os.getcwd()}")
