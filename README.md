<p align="center">
  <img src="assets/readme/banniere.jpg" alt="TV Search Engine" width="100%">
</p>

<h1 align="center">TV Search Engine</h1>

<p align="center">
  Moteur de recherche et de recommandation de séries TV basé sur l'analyse de leurs <b>sous-titres</b>.
</p>

<p align="center">
  <a href="https://github.com/mouhssine572/tvSearchEngine/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/mouhssine572/tvSearchEngine/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.13" src="https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/interface-React-61DAFB?logo=react&logoColor=black">
  <img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-green">
</p>

Vous cherchez la série où un professeur de chimie se met à fabriquer de la drogue, mais le titre vous échappe ? Tapez `drug dealer chemistry teacher` et l'application retrouve *Breaking Bad*. Elle ne compare pas votre requête à un résumé : elle la compare aux **dialogues** de chaque série, en français ou en anglais.

Vous pouvez aussi noter les séries que vous avez vues pour recevoir des recommandations basées sur vos goûts.

## Contexte

Ce projet a été réalisé pendant ma 3ᵉ année de **BUT Informatique**, parcours **AGED** (Administration, gestion et exploitation des données), à l'**IUT Paul Sabatier** de Toulouse, dans le cadre de la SAE du semestre 5 (janvier 2025).

| Auteur                | Statut pendant la SAE |
|-----------------------|-----------------------|
| **Bairoune Mouhssine** | Alternant             |
| **Le Duc Huy**         | Non-alternant         |

Après le BUT, j'ai repris le projet pour corriger ses défauts, le fiabiliser et lui ajouter de nouvelles fonctionnalités (voir [De la SAE à aujourd'hui](#de-la-sae-à-aujourdhui) et le [CHANGELOG](CHANGELOG.md)).

## Aperçu

**Recherche en français**. Chaque résultat affiche les mots-clés de la requête trouvés dans la série et un extrait des dialogues qui justifie le résultat :

![Recherche en français](assets/readme/recherche-fr.jpg)

**Recherche en anglais**. Le score combine la similarité sémantique et un bonus pour chaque mot-clé trouvé :

![Recherche en anglais](assets/readme/recherche-en.jpg)

<table>
  <tr>
    <td width="62%"><b>Notes</b>. Chaque utilisateur note les séries de 1 à 10 :<br><br><img src="assets/readme/notes.jpg" alt="Notes de l'utilisateur"></td>
    <td width="38%"><b>Version mobile</b><br><br><img src="assets/readme/mobile.jpg" alt="Interface sur mobile"></td>
  </tr>
</table>

**Recommandations**. Les séries proches de celles que l'utilisateur a notées 7/10 ou plus. Les séries qu'il a déjà notées sont exclues :

![Recommandations](assets/readme/recommandations.jpg)

## Fonctionnalités

- **Recherche sémantique** : recherche par mots-clés en FR ou EN, basée sur des embeddings [txtai](https://github.com/neuml/txtai) combinés à un bonus de correspondance exacte des mots-clés. La requête est normalisée (minuscules, accents, mots vides, lemmes) et sa langue peut être détectée automatiquement. Le nombre de résultats (3 par défaut) et le bonus sont paramétrables.
- **Explicabilité** : chaque résultat indique les mots-clés trouvés et un extrait des sous-titres.
- **Extraction de mots-clés** : les 1000 termes les plus caractéristiques de chaque série sont extraits par TF-IDF.
- **Notation multi-utilisateurs** : chaque utilisateur peut noter les séries de 1 à 10, modifier ou supprimer ses notes.
- **Recommandation personnalisée** : suggestion des séries les plus proches de celles que l'utilisateur a bien notées, sans les séries qu'il a déjà notées.
- **Métadonnées** : année de première diffusion et genres, récupérés depuis TMDB et renvoyés avec les résultats de recherche.
- **Interface web** : page React servie par l'API FastAPI, utilisable sur mobile, et une version Vite dans `frontend/`.
- **Docker** : image de l'API et `docker-compose` avec un volume pour les données.

## Comment ça marche

```mermaid
flowchart LR
    subgraph Préparation["Préparation des données (une fois)"]
        A[Archives de<br>sous-titres .srt] --> B[Nettoyage<br>encodage, langue,<br>balises HTML]
        B --> C[(SQLite)]
        C --> D[Mots vides,<br>lemmatisation]
        D --> E[Mots-clés<br>TF-IDF]
        E --> F[Embeddings<br>txtai]
    end
    subgraph Recherche["À chaque requête"]
        Q[Requête] --> N[Langue, mots vides,<br>lemmes]
        N --> S[Similarité<br>+ bonus mots-clés]
        F --> S
        S --> R[Top N séries<br>+ extraits]
    end
    R --> API[API FastAPI] --> UI[Interface React]
```

1. Les sous-titres de chaque série sont nettoyés et regroupés par langue dans une base SQLite.
2. Les 1000 mots les plus caractéristiques de chaque série sont extraits par TF-IDF, puis transformés en vecteur par un modèle d'embeddings (`all-MiniLM-L6-v2`).
3. La requête est transformée en vecteur de la même façon. Les séries les plus proches reçoivent en plus un bonus pour chaque mot de la requête présent dans leurs mots-clés.
4. L'API renvoie les meilleures séries avec les mots trouvés et un extrait des dialogues.

## De la SAE à aujourd'hui

### La version de la SAE (janvier 2025)

En binôme, nous avons construit la chaîne complète : récupération et nettoyage des sous-titres, base SQLite, extraction des mots-clés par TF-IDF, recherche par embeddings avec txtai, recommandation, API FastAPI et interface React. Le projet fonctionnait et répondait au sujet, mais avec les limites d'un projet mené en temps limité :

- les embeddings étaient enregistrés avec `pickle` et rechargés à chaque requête ;
- une seule note par série, donc les mêmes recommandations pour tout le monde ;
- des chemins relatifs qui obligeaient à lancer l'API depuis un dossier précis ;
- des tests cassés après une réorganisation du code, sans intégration continue pour le signaler.

### La reprise (novembre 2026)

J'ai repris le projet seul, en commençant par un audit de l'existant : une liste de bugs, de problèmes d'architecture et de fonctionnalités manquantes, traités ensuite un par un, avec un commit par sujet. Principaux changements :

| Avant (SAE)                                | Après la reprise                                                   |
|--------------------------------------------|--------------------------------------------------------------------|
| Plusieurs bugs bloquants (import manquant, mauvais nom de colonne, crash sur une langue inconnue) | Bugs corrigés et couverts par des tests                            |
| Scripts liés par des `sys.path.append`     | Package Python installable (`pyproject.toml`), configuration centralisée |
| Embeddings en `pickle`, rechargés à chaque requête | Format natif de txtai, chargés une fois au démarrage de l'API      |
| Une note par série                         | Utilisateurs et notes dans des tables dédiées, recommandations personnalisées |
| Requête découpée sur les virgules uniquement | Détection de la langue, accents, mots vides, lemmatisation        |
| Résultats sans justification               | Mots-clés trouvés et extrait des dialogues pour chaque résultat    |
| Pertinence jamais mesurée                  | 35 requêtes annotées, précision et succès à k                      |
| React chargé avec Babel dans le navigateur | Interface servie par l'API, version Vite, version mobile           |
| Aucun outillage                            | pytest (~80 % de couverture), ruff, black, pre-commit, GitHub Actions, Docker |

## Ce que ce projet m'a appris

### Pendant la SAE

- **Les données réelles ne sont jamais propres.** Les sous-titres arrivaient dans des archives parfois corrompues, avec des encodages qui variaient d'un fichier à l'autre et sans indication fiable de leur langue. La préparation des données a représenté une grande partie du travail. C'est le cœur du parcours AGED, et ce projet me l'a fait vivre sur un vrai jeu de données.
- **Le traitement automatique du langage.** Tokenisation, mots vides, lemmatisation, TF-IDF : j'ai compris pourquoi chaque étape existe en voyant ce qui se passe sans elle. J'ai aussi découvert la différence entre une recherche *lexicale* (les mêmes mots) et une recherche *sémantique* (le même sens) grâce aux embeddings et à la similarité cosinus.
- **Concevoir une application complète.** Base de données, logique métier, API REST, interface : le projet m'a obligé à réfléchir à la façon dont ces couches communiquent et à ce que chacune doit renvoyer à la suivante.
- **Travailler à deux sur le même code.** Se répartir les modules, fusionner nos modifications avec Git, se mettre d'accord sur les noms et les formats de données.

### Pendant la reprise

- **Relire son propre code avec un œil critique.** Certains défauts ne se voyaient pas pendant la SAE : une erreur de recherche transformée en `NameError` à cause d'un import manquant, des tests qui ne lançaient plus rien. Faire un audit avant de coder m'a permis de prioriser plutôt que de corriger au hasard.
- **Structurer un projet Python qui dure.** Package installable, configuration par variables d'environnement, `logging` au lieu de `print`, annotations de type, exceptions précises plutôt que des `except Exception` qui masquent les erreurs.
- **Penser à la sécurité dès la conception.** Charger un fichier `pickle` peut exécuter du code arbitraire, et un nom de colonne inséré dans une requête SQL doit être vérifié. J'ai remplacé le premier et ajouté une liste blanche pour le second, ainsi qu'une validation des entrées de l'API avec Pydantic.
- **Mesurer avant d'optimiser.** Avant la reprise, je n'avais aucun moyen de savoir si une modification améliorait la recherche. Avec un jeu de requêtes annotées et la précision à k, j'ai pu comparer deux méthodes d'indexation sur des chiffres plutôt que sur une impression.
- **Faire évoluer un modèle de données sans perdre l'existant.** Passer d'une colonne de note unique à des tables `users` et `ratings` demandait de migrer les anciennes notes automatiquement au démarrage.
- **L'outillage d'un projet professionnel.** Tests automatisés et couverture, lint et formatage, intégration continue à chaque push, image Docker : ces outils m'ont fait gagner du temps dès qu'il a fallu modifier du code existant sans rien casser.

### Les compétences du BUT mobilisées

| Compétence du BUT Informatique | Dans ce projet |
|--------------------------------|----------------|
| Réaliser un développement d'application | API FastAPI, moteur de recherche, interface React |
| Optimiser des applications | Embeddings chargés une seule fois, recommandations calculées à partir d'un dictionnaire, évaluation de la pertinence |
| Administrer des systèmes informatiques | Image Docker, `docker-compose`, configuration par variables d'environnement |
| Gérer des données de l'information | Pipeline de nettoyage, base SQLite, modèle utilisateurs / notes, migration |
| Conduire un projet | Audit, priorisation, CHANGELOG, un commit par sujet |
| Travailler dans une équipe informatique | Travail en binôme pendant la SAE, Git, intégration continue |

### Pistes d'amélioration

- Utiliser un modèle d'embeddings multilingue : `all-MiniLM-L6-v2` est entraîné surtout sur de l'anglais, ce qui pénalise les requêtes en français.
- Fiabiliser la détection de la langue sur les requêtes très courtes, où langdetect se trompe parfois.
- Mesurer la pertinence sur un plus grand nombre de requêtes et de séries.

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
│   ├── recom_engine/            # notation (multi-utilisateurs) et recommandation
│   ├── metadata/                # récupération des métadonnées depuis TMDB
│   ├── evaluation/              # requêtes annotées et calcul de la précision à k
│   └── API/                     # API FastAPI
│       └── static/              # interface servie par l'API (index.html, style.css, images)
├── frontend/                    # interface React avec Vite (facultative)
├── tests/                       # tests pytest + base de test
├── Dockerfile, docker-compose.yml
└── CHANGELOG.md, LICENSE
```

### Pipeline de données

1. **Décompression** des archives de sous-titres (`data/subtitles/`).
2. **Détection de la langue** et de l'encodage de chaque fichier `.srt`.
3. **Nettoyage** du texte (balises HTML, ponctuation, espaces).
4. **Regroupement** des sous-titres par série et par langue (`subtitles_fr.txt`, `subtitles_en.txt`).
5. **Insertion** dans la base SQLite (`series` : `serie_nom`, `serie_sub_fr`, `serie_sub_en`).
6. **Extraction des mots-clés** TF-IDF (`serie_kw_fr`, `serie_kw_en`).
7. **Calcul des embeddings** txtai, enregistrés au format txtai dans `data/`.
8. **Métadonnées** (facultatif) : année et genres depuis TMDB (`serie_annee`, `serie_genre`).

### Base de données

| Table     | Colonnes                                                                 |
|-----------|--------------------------------------------------------------------------|
| `series`  | `serie_id`, `serie_nom`, `serie_sub_fr/en`, `serie_kw_fr/en`, `serie_annee`, `serie_genre` |
| `users`   | `user_id` (identifiant choisi par l'utilisateur), `created_at`           |
| `ratings` | `user_id`, `serie_id`, `rating` (1 à 10), `rated_at` — une note par utilisateur et par série |

Les tables `users` et `ratings` sont créées au lancement de l'API. Les notes de l'ancienne colonne `series.serie_note` y sont alors migrées au nom de l'utilisateur `default`, puis la colonne est supprimée.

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

pip install -r requirements-dev.txt   # ou requirements.txt sans les outils de test et de lint
pip install -e . --no-deps
```

Les versions des dépendances sont fixées dans `requirements.txt` (exécution) et `requirements-dev.txt` (tests, couverture, lint).

## Préparation des données

Les données ne sont pas versionnées. Placez les archives de sous-titres dans `data/subtitles/` (un dossier par série), puis :

```bash
# Depuis la racine du projet
# 1. Construire la base SQLite à partir des sous-titres (long)
python -m src.data_cleaning.database_prep

# 2. Retirer les mots vides et lemmatiser les sous-titres
python -m src.data_cleaning.database_clean

# 3. Extraire les mots-clés TF-IDF de chaque langue
python -m src.search_engine.extract_key_words --lang fr
python -m src.search_engine.extract_key_words --lang en

# Facultatif : petite base de test à partir de quelques séries
python -m src.data_cleaning.database_test_prep --out tests/test_series.db
```

Chaque script accepte `--help`, et `--db` pour utiliser une autre base.

### Variables d'environnement

| Variable                | Rôle                                                   | Défaut                 |
|-------------------------|--------------------------------------------------------|------------------------|
| `DB_PATH`               | base SQLite utilisée par l'API et les scripts          | `data/subtitleData.db` |
| `EMBEDDINGS_DIR`        | dossier des index txtai                                | `data/`                |
| `TVSEARCH_INDEX_METHOD` | méthode d'indexation de la recherche (`keywords`, `excerpts`) | `keywords`      |
| `TVSEARCH_FRONTEND_DIR` | dossier de l'interface servie par l'API                | `src/API/static`       |
| `TMDB_API_KEY`          | clé de l'API TMDB (script des métadonnées)             | —                      |

### Métadonnées depuis TMDB

L'année de première diffusion et les genres de chaque série sont récupérés avec l'API de [TMDB](https://developer.themoviedb.org) (clé d'API v3 gratuite, à créer sur le site). Depuis la racine du projet :

```powershell
$env:TMDB_API_KEY = "<clé>"
python -m src.metadata.tmdb            # séries sans métadonnées uniquement
python -m src.metadata.tmdb --overwrite  # toutes les séries
```

Les noms de la base (`breakingbad`) sont associés à leur titre et à leur année (`Breaking Bad`, 2008) dans `src/metadata/titles.json`, pour éviter les homonymes (`V`, `Knight Rider`…). Les genres sont en français par défaut (`--language en-US` pour l'anglais). Sans ce script, la recherche fonctionne et renvoie `null` pour l'année et le genre.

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

L'interface est servie par l'API : une fois l'API lancée, ouvrir `http://127.0.0.1:8000/`. Les affiches sont servies sur `/images/<série>.jpg`. La page appelle l'API avec des URL relatives et charge React depuis un CDN (unpkg), il faut donc un accès à internet. Elle affiche un indicateur pendant les appels à l'API et les messages d'erreur renvoyés par l'API. La mise en page s'adapte aux écrans mobiles.

### Interface Vite (facultative)

Le dossier `frontend/` contient une version de l'interface construite avec [Vite](https://vite.dev) et React 18, en trois pages : recherche, notes (avec pagination) et recommandations. Prérequis : Node.js 20 ou plus récent.

```bash
cd frontend
npm install
npm run dev     # http://localhost:5173, les appels à l'API sont redirigés vers http://127.0.0.1:8000
npm run build   # version de production dans frontend/dist
```

Pour que l'API serve le build Vite à la place de la page statique :

```powershell
$env:TVSEARCH_FRONTEND_DIR = "frontend/dist"
uvicorn src.API.web_services:app
```

## Docker

L'image contient l'API et l'interface (version CPU de torch). Les données ne sont pas dans l'image : le dossier `data/` (base `subtitleData.db`, index txtai) est monté comme volume, et le modèle d'embeddings est gardé dans le volume `hf-cache`.

```bash
docker compose up --build        # API et interface sur http://localhost:8000
docker compose up -d             # en arrière-plan
docker compose logs -f api
docker compose down
```

Au premier lancement, les index txtai sont créés dans `data/` à partir de la base, ce qui prend quelques minutes. Les lancements suivants les réutilisent. La méthode d'indexation se choisit avec la variable `TVSEARCH_INDEX_METHOD` :

```bash
TVSEARCH_INDEX_METHOD=excerpts docker compose up
```

Pour récupérer les métadonnées depuis TMDB avec la même image :

```bash
TMDB_API_KEY=<clé> docker compose run --rm metadata
```

### Recherche en ligne de commande

```bash
python -m src.search_engine.search_engine "vampire nuit"           # langue détectée automatiquement
python -m src.search_engine.search_engine "vampire" --lang en --top-n 5
python -m src.recom_engine.prog_recom_example --user default        # recommandations d'un utilisateur
```

## Endpoints de l'API

| Méthode | Route            | Description                                     | Corps / paramètres                       |
|---------|------------------|-------------------------------------------------|------------------------------------------|
| GET     | `/series-names`  | Liste des séries, triée par nom (paginée)       | `?page=1&page_size=50`                   |
| POST    | `/search`        | Recherche de séries par mots-clés               | `{"query": "...", "lang": "auto" \| "fr" \| "en", "top_n": 3, "keyword_bonus": 0.3}` (seul `query` est obligatoire) |
| GET     | `/recommend`     | Séries recommandées à un utilisateur            | `?user_id=alice&top_n=10`                |
| POST    | `/rate`          | Noter une série (1 à 10), remplace l'ancienne note | `{"user_id": "alice", "serie_name": "...", "rating": 8}` |
| GET     | `/rated-series`  | Séries notées par un utilisateur (paginée)      | `?user_id=alice&page=1&page_size=50`     |
| DELETE  | `/rated-series/{serie_name}` | Supprimer la note d'un utilisateur  | `?user_id=alice`                         |

`user_id` contient 1 à 50 lettres, chiffres, `.`, `_` ou `-`. Un utilisateur est créé à sa première note. Les résultats de `/search` contiennent `year` et `genre` (ou `null` si les métadonnées n'ont pas été récupérées).

Les listes paginées renvoient aussi `page`, `page_size`, `total` (nombre d'éléments) et `pages` (nombre de pages). `page_size` vaut 50 par défaut et 200 au maximum.

### Recommandations

Les séries notées au moins 7/10 (`RECOMMEND_MIN_RATING` dans `src/config.py`) servent de base. Le score d'une série candidate est la moyenne de ses similarités avec ces séries, pondérée par leurs notes : une série notée 10 compte plus qu'une série notée 7. Les séries déjà notées, bien ou mal, ne sont jamais recommandées. Un utilisateur qui n'a encore rien noté au-dessus du seuil reçoit les séries les plus proches d'une autre série du catalogue.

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
pytest --cov --cov-report=term-missing   # avec le rapport de couverture
ruff check src tests     # lint
black --check src tests  # vérification du formatage (black src tests pour formater)
```

La configuration de ruff, black et coverage (lignes de 120 caractères) est dans `pyproject.toml`. Les tests de l'API (`tests/test_api.py`) utilisent le `TestClient` de FastAPI sur une copie de la base de test : ils ne modifient pas `tests/test_series.db`. La couverture est d'environ 80 %.

À chaque push sur `main` et à chaque pull request, le workflow GitHub Actions `.github/workflows/ci.yml` lance trois jobs :
- `lint` : ruff et black ;
- `tests` : pytest avec le rapport de couverture, affiché dans le résumé du workflow et publié en artefact (`coverage.xml`) ;
- `frontend` : build de l'interface Vite.

## Technologies

- **Python** : FastAPI, Uvicorn, SQLite
- **NLP** : txtai, scikit-learn (TF-IDF), NLTK, langdetect, charset-normalizer, pysrt
- **Frontend** : React 18 (page statique avec Babel standalone, ou Vite dans `frontend/`)
- **Outils** : pytest, coverage, ruff, black, GitHub Actions, Docker

## Licence

Projet distribué sous licence MIT (voir [LICENSE](LICENSE)). Les changements sont listés dans le [CHANGELOG](CHANGELOG.md).
