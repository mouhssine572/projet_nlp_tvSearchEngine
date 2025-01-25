import sqlite3

def create_test_database(bdd_path, bdd_test_path, series_names):
    # Connexion à la base de données principale
    conn_main = sqlite3.connect(bdd_path)
    cursor_main = conn_main.cursor()

    # Connexion à la base de données de test
    conn_test = sqlite3.connect(bdd_test_path)
    cursor_test = conn_test.cursor()

    # Créer la table dans la base de données de test (identique à celle de la base principale)
    cursor_test.execute('''CREATE TABLE IF NOT EXISTS series (
                            serie_id INTEGER PRIMARY KEY,
                            serie_nom TEXT,
                            serie_sub_fr TEXT,
                            serie_sub_en TEXT,
                            serie_kw_fr TEXT,
                            serie_kw_en TEXT
                        )''')

    # Sélectionner les séries demandées dans la base de données principale
    cursor_main.execute('''SELECT * FROM series WHERE serie_nom IN (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                        tuple(series_names))

    # Récupérer toutes les lignes correspondant aux séries demandées
    rows = cursor_main.fetchall()

    # Insérer les lignes dans la base de données de test
    cursor_test.executemany('''INSERT INTO series (serie_id, serie_nom, serie_sub_fr, serie_sub_en, serie_kw_fr, serie_kw_en)
                               VALUES (?, ?, ?, ?, ?, ?)''', rows)

    # Commit des changements et fermeture des connexions
    conn_test.commit()
    conn_main.close()
    conn_test.close()

    print(f"Base de données de test créée à l'emplacement {bdd_test_path} avec {len(rows)} séries.")

# Liste des séries à extraire
series_noms = ['breakingbad', 'lost', 'californication', 'thevampirediaries', 
                'thesopranos', 'prisonbreak', 'greysanatomy', 'friends', 
                'futurama', 'dexter']

# Chemins des bases de données
bdd_path = '../../data/subtitleData.db'
bdd_test_path = '../../data/test_series.db'

# Création de la base de données de test
create_test_database(bdd_path, bdd_test_path, series_noms)
