FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    NLTK_DATA=/usr/share/nltk_data

WORKDIR /app

# Version CPU de torch (beaucoup plus légère que la version CUDA), puis les autres dépendances
COPY requirements.txt .
RUN pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements.txt \
    && python -m nltk.downloader -d "$NLTK_DATA" stopwords wordnet

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-deps -e .

# Les données (base SQLite, index txtai) sont montées dans /app/data par docker-compose
VOLUME ["/app/data"]
EXPOSE 8000

CMD ["uvicorn", "src.API.web_services:app", "--host", "0.0.0.0", "--port", "8000"]
