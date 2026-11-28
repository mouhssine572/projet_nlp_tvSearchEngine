import pytest
from fastapi.testclient import TestClient

from src.API import web_services
from src.utile import print_all_series_names

ALL_SERIES = sorted(print_all_series_names("tests/test_series.db"))


@pytest.fixture
def client(db_copy, keyword_indexes, monkeypatch):
    """Client de l'API branché sur une copie de la base de test et sur les index déjà construits."""
    monkeypatch.setattr(web_services, "DB_PATH", db_copy)
    monkeypatch.setattr(web_services, "INDEX_METHOD", "keywords")
    monkeypatch.setattr(
        web_services, "load_or_create_embeddings", lambda db, name, column, path: keyword_indexes[column[-2:]]
    )
    with TestClient(web_services.app) as test_client:
        yield test_client


def rate(client, user_id, serie, rating):
    return client.post("/rate", json={"user_id": user_id, "serie_name": serie, "rating": rating})


# --- Liste des séries ---


def test_series_names(client):
    data = client.get("/series-names").json()
    assert data["series"] == ALL_SERIES
    assert data["total"] == len(ALL_SERIES)
    assert (data["page"], data["pages"]) == (1, 1)


def test_series_names_pagination(client):
    page1 = client.get("/series-names", params={"page": 1, "page_size": 4}).json()
    page3 = client.get("/series-names", params={"page": 3, "page_size": 4}).json()
    assert page1["series"] == ALL_SERIES[:4]
    assert page3["series"] == ALL_SERIES[8:]
    assert page1["pages"] == 3
    assert client.get("/series-names", params={"page": 4, "page_size": 4}).json()["series"] == []


@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 0}, {"page_size": 201}, {"page": "abc"}])
def test_series_names_pagination_invalide(client, params):
    assert client.get("/series-names", params=params).status_code == 422


# --- Recherche ---


def test_search(client):
    response = client.post("/search", json={"query": "vampire", "lang": "en", "top_n": 2})
    assert response.status_code == 200
    data = response.json()
    assert data["lang"] == "en"
    assert len(data["results"]) == 2
    assert {"serie", "score", "keywords", "excerpt", "year", "genre"} <= set(data["results"][0])


def test_search_requete_invalide(client):
    assert client.post("/search", json={"lang": "en"}).status_code == 422
    assert client.post("/search", json={"query": "x", "lang": "de"}).status_code == 422
    assert client.post("/search", json={"query": "", "lang": "en"}).status_code == 422


def test_erreur_serveur_renvoie_un_message(client, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("index cassé")

    monkeypatch.setattr(web_services, "search_series", broken)
    response = client.post("/search", json={"query": "vampire", "lang": "en"})
    assert response.status_code == 500
    assert response.json()["detail"] == "RuntimeError: index cassé"


# --- Notes multi-utilisateurs ---


def test_rate_et_rated_series(client):
    assert rate(client, "alice", "dexter", 9).status_code == 200
    assert rate(client, "bob", "friends", 6).status_code == 200
    alice = client.get("/rated-series", params={"user_id": "alice"}).json()
    assert alice["rated_series"] == [{"serie": "dexter", "rating": 9}]
    assert alice["total"] == 1


def test_anciennes_notes_migrees(client):
    data = client.get("/rated-series", params={"user_id": "default"}).json()
    assert data["rated_series"] == [{"serie": "breakingbad", "rating": 8.5}]


def test_rate_serie_inconnue(client):
    assert rate(client, "alice", "serie_inconnue", 5).status_code == 404


@pytest.mark.parametrize(
    "body",
    [{"serie_name": "dexter", "rating": 5}, {"user_id": "a b", "serie_name": "dexter", "rating": 5}],
)
def test_rate_utilisateur_invalide(client, body):
    assert client.post("/rate", json=body).status_code == 422


def test_rated_series_pagination(client):
    for serie in ["lost", "dexter", "friends"]:
        rate(client, "alice", serie, 7)
    data = client.get("/rated-series", params={"user_id": "alice", "page": 2, "page_size": 2}).json()
    assert data["rated_series"] == [{"serie": "lost", "rating": 7}]
    assert (data["total"], data["pages"]) == (3, 2)


def test_rated_series_sans_utilisateur(client):
    assert client.get("/rated-series").status_code == 422


def test_supprimer_une_note(client):
    rate(client, "alice", "dexter", 9)
    rate(client, "bob", "dexter", 4)
    response = client.delete("/rated-series/dexter", params={"user_id": "alice"})
    assert response.status_code == 200
    assert client.get("/rated-series", params={"user_id": "alice"}).json()["rated_series"] == []
    assert client.get("/rated-series", params={"user_id": "bob"}).json()["total"] == 1
    assert client.delete("/rated-series/dexter", params={"user_id": "alice"}).status_code == 404


# --- Recommandations ---


def test_recommend_par_utilisateur(client):
    rate(client, "alice", "dexter", 10)
    rate(client, "alice", "friends", 3)
    data = client.get("/recommend", params={"user_id": "alice", "top_n": 5}).json()
    assert data["user_id"] == "alice"
    assert 0 < len(data["recommendations"]) <= 5
    assert not {"dexter", "friends"} & set(data["recommendations"])


def test_recommend_sans_utilisateur(client):
    assert client.get("/recommend").status_code == 422


# --- Interface web ---


def test_interface_servie(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "unpkg.com/react@" in response.text  # React chargé depuis un CDN
    assert "http://127.0.0.1:8000" not in response.text  # URL relatives


def test_feuille_de_style_et_images_servies(client):
    assert client.get("/style.css").status_code == 200
    response = client.get("/images/dexter.jpg")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"


def test_code_python_non_servi(client):
    assert client.get("/web_services.py").status_code == 404
    assert client.get("/images/inconnue.jpg").status_code == 404
