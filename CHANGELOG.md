# Changelog

Les changements notables du projet sont listés dans ce fichier.
Le format s'inspire de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

## [Non publié]

### Ajouté

- Lemmatisation des mots de la requête (WordNet, comme les sous-titres) pour le bonus des mots-clés : `vampires` correspond au mot-clé `vampire`.
- Variables d'environnement `DB_PATH` et `EMBEDDINGS_DIR`.
- Configuration pre-commit (ruff, black et vérifications de base).
- Tests du pipeline de données (`tests/test_data_cleaning.py`) et du gestionnaire d'erreurs de l'API.

### Modifié

- `src/data_cleaning` devient un package : imports `src.…` au lieu de `sys.path`, scripts lancés avec `python -m` et options `--db`, `--subtitles`, `--out`. Les scripts de recherche, d'extraction des mots-clés et de recommandation en ligne de commande utilisent aussi `src/config.py`.
- `LanguageClassifier.py` renommé en `language_detection.py`. C'est désormais la seule implémentation de `detect_file_language`, réutilisée par `subtitle_cleaning`, qui détecte la langue sur le texte nettoyé.
- Les ressources NLTK sont téléchargées à la demande et non plus à l'import de `text_preprocessing`.
- Erreurs : `search_series` ne dépend plus de FastAPI et ne masque plus les exceptions. L'API remplace les `except Exception` de chaque route par un gestionnaire commun (`RuntimeError`, `sqlite3.Error` → 500 avec un message). Une requête vide est refusée (422).
- Dépendances : `colorama` et `gensim` (inutilisées) retirées, versions minimales dans `pyproject.toml`, setuptools ≥ 77.

### Corrigé

- Pipeline de données : la colonne `serie_name` devient `serie_nom` comme dans le reste du projet. `database_clean` appelait une fonction inexistante (`nettoyer_texte`). `database_builder` réutilisait les sous-titres de la série précédente quand un fichier manquait, et le préfixe `fr: ` / `en: ` n'est plus ajouté aux sous-titres regroupés.
- `prog_recom_example.py` construisait l'index de mots-clés à partir des sous-titres complets (`serie_sub_fr`).

## [0.2.0] — 2026-11-27

Reprise du projet après la SAE : fiabilisation, nouvelles fonctionnalités et outillage.

### Ajouté

- **Recherche** : normalisation de la requête (minuscules, accents, mots vides), détection automatique de la langue, nombre de résultats et bonus des mots-clés paramétrables, mots-clés trouvés et extrait des sous-titres dans chaque résultat.
- **Indexation par extraits** : en plus de l'index de mots-clés, une méthode `excerpts` indexe des extraits de sous-titres. La méthode se choisit dans `src/config.py` ou avec `TVSEARCH_INDEX_METHOD`.
- **Évaluation de la pertinence** : 35 requêtes annotées et calcul de la précision et du succès à k (`python -m src.evaluation.evaluate`).
- **Notes multi-utilisateurs** : tables `users` et `ratings`, identifiant utilisateur dans les routes de notation, route `DELETE /rated-series/{serie_name}` pour supprimer une note.
- **Recommandations personnalisées** : calculées par utilisateur à partir des séries notées au moins 7/10. Les séries déjà notées sont exclues.
- **Métadonnées** : colonnes `serie_annee` et `serie_genre`, script `python -m src.metadata.tmdb` qui les récupère depuis TMDB, année et genre renvoyés dans les résultats de recherche.
- **Pagination** de `/series-names` et `/rated-series` (`page`, `page_size`, `total`, `pages`).
- **Interface servie par l'API** sur `http://127.0.0.1:8000/`, avec indicateurs de chargement, messages d'erreur de l'API et mise en page adaptée aux mobiles.
- **Interface Vite** (`frontend/`) : pages de recherche, de notation (avec pagination) et de recommandation.
- **Docker** : `Dockerfile` et `docker-compose.yml` avec un volume pour les données et le cache du modèle.
- **Qualité** : configuration de ruff et black, intégration continue GitHub Actions (lint, tests avec rapport de couverture, build du frontend), tests de l'API avec `TestClient`.
- Licence MIT et ce CHANGELOG.

### Modifié

- Projet installable avec `pyproject.toml`, imports de package au lieu de `sys.path`, chemins centralisés dans `src/config.py`.
- Embeddings chargés une seule fois au démarrage de l'API.
- Embeddings enregistrés au format natif de txtai au lieu de pickle. Ils sont générés au premier lancement et ne sont plus versionnés.
- Les notes de l'ancienne colonne `series.serie_note` sont migrées vers la table `ratings` (utilisateur `default`).
- Interface : URL relatives et React chargé depuis un CDN au lieu des fichiers locaux.
- Versions des dépendances fixées dans `requirements.txt` (et `requirements-dev.txt` pour le développement).
- `print` remplacés par le module `logging`, annotations de type et docstrings ajoutées.

### Corrigé

- Erreur 404 au lieu de 500 quand la série à noter est introuvable.
- Gestion des notes absentes et colonne de mots-clés utilisée par les recommandations.
- Import cassé dans les tests du moteur de recherche.
- Affichage des recommandations dans l'interface.

### Sécurité

- Validation des noms de colonnes SQL construits dynamiquement et des entrées de l'API.
- Suppression du chargement de fichiers pickle, qui pouvait exécuter du code arbitraire.
- Seul le dossier `static/` est servi par l'API, pas le code Python.

## [0.1.0] — 2025-02-01

Version rendue dans le cadre de la SAE S5.

- Pipeline de nettoyage des sous-titres et construction de la base SQLite.
- Extraction des mots-clés par TF-IDF.
- Recherche sémantique avec txtai, notation des séries et recommandations.
- API FastAPI et interface React.
