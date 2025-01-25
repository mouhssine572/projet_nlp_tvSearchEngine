import txtai
import asyncio
import sqlite3
from fastapi import HTTPException

# Initialize the txtai embeddings instance
embeddings = txtai.embeddings.Embeddings()

# Connect to the SQLite database
conn = sqlite3.connect('D://xampp//htdocs//sae//src//subtitleData.db')
cursor = conn.cursor()

# Fetch series data (names and keywords)
cursor.execute("SELECT serie_nom, serie_kw_en FROM series;")
rows = cursor.fetchall()

# Index the data in txtai (using series as identifiers)
data = []
for row in rows:
    serie_nom, serie_kw_en = row
    data.append(serie_kw_en)

embeddings.index((i, text, None) for i, text in enumerate(data))

# Function to preprocess query text
def preprocess_text(text):
    return set(text.lower().split(', '))  # Convert the keyword string into a set

# Function to search for series
async def rechercher_series(query: str):
    try:
        # Preprocess the query for keyword extraction
        query_keywords = preprocess_text(query)

        # Perform the search in txtai
        results = embeddings.search(query, 128)

        # Create a list of series with their scores
        scored_results = []
        for result in results:
            serie_nom = rows[result[0]][0]  # Series name
            score = result[1]

            # Extract keywords from the series
            serie_keywords = preprocess_text(rows[result[0]][1])  # Series keywords

            # Add a bonus based on matching keywords
            bonus = len(query_keywords.intersection(serie_keywords)) * 0.3  # 0.3 bonus per matching keyword
            score += bonus

            scored_results.append((serie_nom, score))

        # Sort results by score in descending order
        scored_results.sort(key=lambda x: x[1], reverse=True)

        # Return the top 3 series
        return scored_results[:3]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during search: {e}")

# Example API-friendly structure for FastAPI usage
async def handle_search_api(query: str):
    results = await rechercher_series(query)
    return {"query": query, "results": [{"serie": r[0], "score": round(r[1], 4)} for r in results]}

# Close the database connection when the script ends
conn.close()

# Define the search query
query = "plane, crash, island"

# Test the function
async def test_search():
    results = await rechercher_series(query)
    print(f"Results for query '{query}':")
    for result in results:
        print(f"Series: {result[0]}, Score: {result[1]}")

# Run the test in a running event loop
loop = asyncio.get_event_loop()
if loop.is_running():
    loop.create_task(test_search())
else:
    loop.run_until_complete(test_search())
