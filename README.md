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
├── data/                        # (non versionné) sous-titres bruts, base SQLite et index
│   ├── subtitles/               # un dossier par série contenant les .srt
│   ├── subtitleData.db          # base générée par le pipeline
│   └── embeddings_*_<langue>/   # index txtai générés au premier lancement
├── src/
│   ├── utile.py                 # fonctions partagées (BDD, embeddings)
│   ├── data_cleaning/           # pipeline : dézippage, nettoyage, détection de langue, création BDD
│   ├── search_engine/           # extraction TF-IDF + moteur de recherche
│   ├── recom_engine/            # notation et recommandation
│   ├── evaluation/              # requêtes annotées et calcul de la précision à k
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
7. **Calcul des embeddings** txtai, enregistrés au format txtai dans `data/`.

## Installation

Prérequis : Python 3.13 (version utilisée par l'intégration continue).

```bash
git clone <url-du-repo>
cd tvSearchEngine
python -m venv env
# Windows
env\Scripts\activate
# Linux / macOS
source env/bin/activate

pip install -r requirements.txt
pip install -e . --no-deps
```

Les versions des dépendances sont fixées dans `requirements.txt`.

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

### Génération des embeddings

Les embeddings ne sont pas versionnés : ils sont générés à partir de la base au premier lancement de l'API (ou à la première recherche en ligne de commande), puis réutilisés aux lancements suivants. Chaque index est un dossier au format natif de txtai (`embeddings.save()`), accompagné d'un fichier `rows.json` qui contient les noms des séries et leurs mots-clés :

| Index                         | Contenu                                         |
|-------------------------------|-------------------------------------------------|
| `data/embeddings_keywords_fr` | un vecteur par série (mots-clés TF-IDF, FR)     |
| `data/embeddings_keywords_en` | un vecteur par série (mots-clés TF-IDF, EN)     |
| `data/embeddings_excerpts_<langue>` | extraits de sous-titres (méthode `excerpts`) |

Ce format remplace les anciens fichiers `.pkl` : le chargement d'un fichier pickle peut exécuter du code arbitraire, alors que txtai enregistre sa configuration en JSON et les vecteurs dans un index Faiss.

Pour régénérer les embeddings (par exemple après avoir mis à jour les mots-clés), il suffit de supprimer les dossiers correspondants :

```bash
rm -rf data/embeddings_*
```

Ils seront recréés au prochain lancement. Le premier lancement télécharge aussi le modèle `all-MiniLM-L6-v2` depuis Hugging Face.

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

## Évaluation de la pertinence

Le fichier `src/evaluation/queries.json` contient 35 requêtes annotées (19 en anglais, 16 en français). Chaque requête est associée aux séries jugées pertinentes. Pour lancer l'évaluation, depuis la racine du projet :

```bash
python -m src.evaluation.evaluate --k 1 3 5
```

Le script calcule deux mesures, requête par requête puis en moyenne :
- la **précision à k** (P@k) : proportion de séries pertinentes parmi les k premiers résultats ;
- le **succès à k** : proportion de requêtes dont au moins une série pertinente apparaît dans les k premiers résultats.

Résultats avec l'index de mots-clés actuel (128 séries, bonus de 0,3 par mot-clé) :

| k | P@k  | Succès@k |
|---|------|----------|
| 1 | 0,71 | 0,71     |
| 3 | 0,37 | 0,83     |
| 5 | 0,27 | 0,89     |

La P@3 et la P@5 sont basses en partie parce que beaucoup de requêtes n'ont qu'une ou deux séries pertinentes : avec une seule série pertinente, la P@3 ne peut pas dépasser 0,33. Le succès à k est plus parlant : la bonne série est en tête 7 fois sur 10 et dans le top 3 plus de 8 fois sur 10.

Principaux échecs :
- requêtes qui décrivent l'histoire plutôt que les dialogues (« roman empire legion caesar », « writer los angeles sex alcohol ») : ces mots apparaissent peu dans les sous-titres ;
- requêtes françaises proches du vocabulaire d'autres séries (« drogue laboratoire professeur de chimie ») : le modèle d'embeddings (`all-MiniLM-L6-v2`) est entraîné surtout sur de l'anglais.

### Méthodes d'indexation

Deux méthodes d'indexation sont disponibles pour la recherche :
- `keywords` (par défaut) : un vecteur par série, calculé sur sa liste de mots-clés TF-IDF ;
- `excerpts` : jusqu'à 50 extraits de 100 mots par série, répartis sur l'ensemble de ses sous-titres. Une série reçoit le score de son extrait le plus proche de la requête.

La méthode se choisit dans `src/config.py` (`INDEX_METHOD`, `EXCERPT_WORDS`, `EXCERPTS_PER_SERIES`) ou avec une variable d'environnement, sans modifier le code :

```powershell
$env:TVSEARCH_INDEX_METHOD = "excerpts"
python -m uvicorn src.API.web_services:app --reload
```

L'index d'extraits est construit au premier lancement à partir des sous-titres de la base, puis enregistré dans `data/embeddings_excerpts_<langue>/`. Les recommandations utilisent toujours l'index de mots-clés.

Pour comparer les deux méthodes à partir de la même base :

```bash
python -m src.evaluation.evaluate --db tests/test_series.db --methods keywords excerpts
python -m src.evaluation.evaluate --db tests/test_series.db --methods keywords excerpts --keyword-bonus 0
```

Résultats sur la base de test (10 séries, 20 requêtes) :

| Méthode    | Bonus | P@1  | Succès@3 |
|------------|-------|------|----------|
| `keywords` | 0,3   | 0,90 | 0,95     |
| `excerpts` | 0,3   | 0,95 | 0,95     |
| `keywords` | 0     | 0,65 | 0,85     |
| `excerpts` | 0     | 0,65 | 0,80     |

Avec le bonus, les extraits font légèrement mieux : ils corrigent la requête française « drogue laboratoire professeur de chimie », que l'index de mots-clés classait mal. Sans le bonus, les deux méthodes sont équivalentes. L'écart vient donc surtout de la combinaison avec le bonus des mots-clés. Sur 10 séries, une requête de plus ou de moins change la P@1 de 0,05 : ces résultats doivent être confirmés sur la base complète. L'index d'extraits est aussi plus long à construire (500 vecteurs au lieu de 10 sur la base de test), c'est pourquoi `keywords` reste la méthode par défaut.

## Tests et qualité du code

```bash
pytest tests/
ruff check src tests     # lint
black --check src tests  # vérification du formatage (black src tests pour formater)
```

La configuration de ruff et black (lignes de 120 caractères) est dans `pyproject.toml`. À chaque push sur `main` et à chaque pull request, le workflow GitHub Actions `.github/workflows/ci.yml` lance le lint puis les tests.

## Technologies

- **Python** : FastAPI, Uvicorn, SQLite
- **NLP** : txtai, scikit-learn (TF-IDF), NLTK, langdetect, charset-normalizer, pysrt
- **Frontend** : React (sans build, via Babel standalone)
