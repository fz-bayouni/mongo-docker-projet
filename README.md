# Mini-projet Docker : MongoDB + Mongo Express

**Auteure :** Fatima Zahra Bayouni · 2ème année Intelligence Artificielle – Option Big Data

Chargement et consultation d'un jeu de données dans MongoDB, avec une interface web (Mongo Express), le tout lancé par **une seule commande**.

## Jeu de données

`data/annonces_location.csv` : 300 annonces de location (Rabat, Salé, Témara, Tamesna, Kénitra).
Colonnes : `id, ville, quartier, type_bien, surface_m2, chambres, etage, meuble, prix_mad, date_publication`.

> Les données sont **synthétiques** : elles sont générées par `generate_dataset.py` (graine fixe, résultat reproductible). Elles ne représentent pas de vraies annonces.

## Architecture

| Service | Image | Rôle |
|---|---|---|
| `mongo` | `mongo:7` | Base de données. Volume **`mongo_data`** pour la persistance |
| `mongo-express` | `mongo-express:1.0.2` | Interface web de consultation (port **8081**) |
| `loader` | construite par notre **Dockerfile** (`loader/`) | Charge le CSV dans MongoDB, affiche des requêtes d'exemple, puis s'arrête |

Ordre de démarrage : `mongo` (healthcheck OK) → `mongo-express` et `loader`.

```
mongo-docker-projet/
├── docker-compose.yml
├── .env.example          # modèle d'identifiants à copier vers .env
├── generate_dataset.py   # génère le CSV synthétique
├── data/annonces_location.csv
└── loader/
    ├── Dockerfile        # écrit par moi (FROM, WORKDIR, COPY, RUN, CMD)
    ├── requirements.txt
    └── loader.py
```

## Prérequis

Docker Desktop installé et démarré (voir l'exposé). Vérifier : `docker --version` et `docker compose version`.

## Configuration

Le fichier `.env` n'est pas versionné. Avant le premier lancement, copier le modèle :

```powershell
Copy-Item .env.example .env
```

Sous Linux ou macOS :

```bash
cp .env.example .env
```

Les valeurs de `.env.example` sont des identifiants de démonstration locaux. Elles peuvent être modifiées dans `.env` avant de lancer Docker Compose.

## Lancement

```bash
cd mongo-docker-projet
docker compose up
```

Au premier lancement, Docker télécharge les images et construit celle du `loader`. Le `loader` affiche :
`300 documents insérés dans immobilier.annonces`, puis des statistiques (prix moyen par ville, annonces les plus chères...).

## Consulter les données

1. Ouvrir **http://localhost:8081**
2. Se connecter : utilisateur `fz`, mot de passe `docker2026` (défini dans `.env`)
3. Cliquer sur la base **immobilier** puis sur la collection **annonces**
4. Dans la barre de recherche, essayer un filtre, par exemple : `{ "ville": "Rabat", "meuble": true }`

Autres requêtes à tester : `{ "prix_mad": { "$lt": 4000 } }` et `{ "type_bien": "Villa" }`.

## Vérifier la persistance (volume)

```bash
docker compose down        # arrête et supprime les conteneurs (le volume reste)
docker compose up -d       # relance : les données sont toujours là
docker volume ls           # on voit le volume ..._mongo_data
```

Le `loader` détecte que la collection contient déjà des données et ne les recharge pas.

## Commandes utiles

| Commande | Effet |
|---|---|
| `docker compose up -d` | Lance en arrière-plan |
| `docker compose ps -a` | État des services (`loader` : *Exited (0)* = normal) |
| `docker compose logs loader` | Résultat du chargement |
| `docker compose down` | Arrête tout (garde les données) |
| `docker compose down -v` | Arrête tout **et supprime le volume** (repart de zéro) |
| `docker compose up --build` | Reconstruit l'image du `loader` après modification |

## Utiliser un autre jeu de données

Remplacer le fichier CSV dans `data/`, adapter `CSV_FILE` dans `docker-compose.yml` (et les champs numériques `INT_FIELDS` dans `loader/loader.py`), puis `docker compose down -v` et `docker compose up --build`.

## Problèmes fréquents

- **Port 8081 déjà utilisé** : changer `"8081:8081"` en `"8082:8081"` dans `docker-compose.yml`.
- **Mongo Express affiche une erreur de connexion au début** : il redémarre tout seul (`restart: on-failure`), patienter quelques secondes.
- **`Virtualization support not detected`** : activer la virtualisation dans le BIOS et installer/mettre à jour WSL 2 (`wsl --install`, `wsl --update`).
