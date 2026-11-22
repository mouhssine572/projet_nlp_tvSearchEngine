# TV Search Engine

Moteur de recherche et de recommandation de séries TV basé sur l'analyse de leurs **sous-titres**.

L'utilisateur saisit des mots-clés (en français ou en anglais) et l'application retrouve les séries dont les dialogues correspondent le mieux à la requête. Il peut aussi noter les séries pour obtenir des recommandations personnalisées.

Projet réalisé dans le cadre de la SAE S5.

## Auteurs

- **Bairoune Mouhssine** — Alternant
- **Le Duc Huy** — Non-alternant

## Fonctionnalités

- **Recherche sémantique** : recherche par mots-clés en FR ou EN, basée sur des embeddings [txtai](https://github.com/neuml/txtai) combinés à un bonus de correspondance exacte des mots-clés. La requête est normalisée (minuscules, accents, mots vides) et sa langue peut être détectée automatiquement ; le nombre de résultats (3 par défaut) et le bonus sont paramétrables.
- **Explicabilité** : chaque résultat indique les mots-clés trouvés et un extrait des sous-titres.
- **Extraction de mots-clés** : les 1000 termes les plus caractéristiques de chaque série sont extraits par TF-IDF.
- **Notation** : chaque série peut être notée de 1 à 10.
- **Recommandation** : suggestion de séries similaires, pondérée par les notes données par l'utilisateur.
- **Interface web** : page React connectée à une API FastAPI.

## Architecture

```
tvSearchEngine/
├── data/                        # (non versionné) sous-titres bruts + base SQLite
│   ├── subtitles/               # un dossier par série contenant les .srt
│   └── subtitleData.db          # base générée par le pipeline
├── src/
│   ├── utile.py                 # fonctions partagées (BDD, embeddings)
│   ├── precomputed_embeddings_fr.pkl
│   ├── precomputed_embeddings_en.pkl
│   ├── data_cleaning/           # pipeline : dézippage, nettoyage, détection de langue, création BDD
│   ├── search_engine/           # extraction TF-IDF + moteur de recherche
│   ├── recom_engine/            # notation et recommandation
│   └── API/                     # API FastAPI + frontend React (index.html, images)
└── tests/                       # tests pytest + base de test
```

### Pipeline de données

1. **Décompression** des archives de sous-titres (`data/subtitles/`).
2. **Détection de la langue** et de l'encodage de chaque fichier `.srt`.
3. **Nettoyage** du texte (balises HTML, ponctuation, espaces).
4. **Regroupement** des sous-titres par série et par langue (`subtitles_fr.txt`, `subtitles_en.txt`).
5. **Insertion** dans la base SQLite (`series` : `serie_nom`, `serie_sub_fr`, `serie_sub_en`).
6. **Extraction des mots-clés** TF-IDF (`serie_kw_fr`, `serie_kw_en`).
7. **Calcul des embeddings** txtai, mis en cache dans les fichiers `.pkl`.

## Installation

Prérequis : Python 3.12.

```bash
git clone <url-du-repo>
cd tvSearchEngine
python -m venv env
# Windows
env\Scripts\activate
# Linux / macOS
source env/bin/activate

pip install -e ".[dev]"
```

## Préparation des données

Les données ne sont pas versionnées. Placez les archives de sous-titres dans `data/subtitles/` (un dossier par série), puis :

```bash
# 1. Construire la base SQLite à partir des sous-titres (long)
cd src/data_cleaning
python database_prep.py

# 2. Extraire les mots-clés (régler la langue en tête du fichier)
cd ../search_engine
python extract_key_words.py
```

Les fichiers d'embeddings (`precomputed_embeddings_*.pkl`) sont générés automatiquement à la première recherche s'ils n'existent pas.

## Lancement

### API

Depuis la racine du projet (après `pip install -e .`) :

```bash
uvicorn src.API.web_services:app --reload
```

L'API est alors disponible sur `http://127.0.0.1:8000` et sa documentation interactive sur `http://127.0.0.1:8000/docs`.

### Interface web

Ouvrir `src/API/index.html` dans un navigateur, l'API étant lancée.

### Recherche en ligne de commande

```bash
cd src/search_engine
python search_engine.py
```

## Endpoints de l'API

| Méthode | Route            | Description                                     | Corps / paramètres                       |
|---------|------------------|-------------------------------------------------|------------------------------------------|
| GET     | `/series-names`  | Liste de toutes les séries                      | —                                        |
| POST    | `/search`        | Recherche de séries par mots-clés               | `{"query": "...", "lang": "auto" \| "fr" \| "en", "top_n": 3, "keyword_bonus": 0.3}` (seul `query` est obligatoire) |
| GET     | `/recommend`     | Séries recommandées                             | `?top_n=10`                              |
| POST    | `/rate`          | Noter une série (1 à 10)                        | `{"serie_name": "...", "rating": 8}`     |
| GET     | `/rated-series`  | Liste des séries notées                         | —                                        |

Exemple :

```bash
curl -X POST http://127.0.0.1:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "vampire, nuit, sang", "lang": "fr"}'
```

## Tests

```bash
pytest tests/
```

## Technologies

- **Python** : FastAPI, Uvicorn, SQLite
- **NLP** : txtai, scikit-learn (TF-IDF), NLTK, langdetect, charset-normalizer, pysrt
- **Frontend** : React (sans build, via Babel standalone)
