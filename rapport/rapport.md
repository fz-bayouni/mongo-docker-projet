# Rapport de mini-projet Docker : MongoDB et Mongo Express

**Auteure :** Fatima Zahra Bayouni  
**Date :** 2 octobre 2026

## 1. Objectif du projet

Ce mini-projet a été réalisé dans le cadre de l'exposé sur Docker en deuxième année Intelligence Artificielle, option Big Data. L'objectif est de charger un jeu de données dans MongoDB et de le consulter à travers une interface web, Mongo Express, avec une seule commande Docker Compose.

Le projet répond aux exigences demandées : un Dockerfile écrit pour le chargeur, un fichier `docker-compose.yml` avec plusieurs services, un volume pour la persistance et un lancement par `docker compose up`.

## 2. Jeu de données

Le fichier `data/annonces_location.csv` contient 300 annonces de location synthétiques. Il est généré par `generate_dataset.py` avec la graine fixe `2026`, ce qui rend le résultat reproductible. Les colonnes sont les suivantes : `id`, `ville`, `quartier`, `type_bien`, `surface_m2`, `chambres`, `etage`, `meuble`, `prix_mad` et `date_publication`.

Sur le fichier fourni, les 300 annonces se répartissent ainsi :

| Ville | Nombre d'annonces | Prix moyen (MAD) |
|---|---:|---:|
| Rabat | 65 | 10 451 |
| Kénitra | 65 | 4 971 |
| Témara | 60 | 7 102 |
| Salé | 57 | 5 776 |
| Tamesna | 53 | 4 981 |

Les types de biens sont principalement des appartements (195), puis des studios (68) et des villas (37). Le prix moyen global est d'environ 6 739 MAD. Les trois annonces les plus chères sont des villas à Rabat : 46 260 MAD pour un bien de 292 m² à Yacoub El Mansour, 39 480 MAD pour 264 m² à Agdal et 36 320 MAD pour 270 m² à Souissi.

Les données sont fictives. Elles servent uniquement à illustrer le fonctionnement de Docker et de MongoDB.

## 3. Architecture Docker

Le fichier `docker-compose.yml` définit trois services.

| Service | Image ou construction | Rôle |
|---|---|---|
| `mongo` | `mongo:7` | Serveur MongoDB avec le volume `mongo_data` pour la persistance |
| `mongo-express` | `mongo-express:1.0.2` | Interface web de consultation exposée sur le port 8081 |
| `loader` | Construite avec `loader/Dockerfile` | Charge le CSV dans MongoDB, affiche des requêtes d'exemple puis s'arrête |

MongoDB possède un healthcheck qui vérifie que le serveur répond avec `db.adminCommand('ping').ok`. Les services `mongo-express` et `loader` utilisent `depends_on` avec la condition `service_healthy` : ils ne démarrent qu'une fois MongoDB prêt.

Le service `loader` reçoit le fichier CSV grâce à un volume en lecture seule : `./data:/data:ro`. Le volume nommé `mongo_data` est monté sur `/data/db` dans MongoDB. Les données survivent donc à un `docker compose down`, qui supprime les conteneurs sans supprimer les volumes.

## 4. Dockerfile du chargeur

Le Dockerfile du dossier `loader/` utilise une image Python légère :

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY loader.py .
CMD ["python", "loader.py"]
```

Les dépendances sont copiées et installées avant le script. Cette séparation permet de réutiliser le cache Docker lorsque seul `loader.py` change. Le fichier `requirements.txt` contient `pymongo==4.8.0`.

## 5. Fonctionnement du chargement

Le script `loader/loader.py` se connecte à MongoDB avec l'URI transmise par la variable d'environnement `MONGO_URI`. Il effectue jusqu'à 20 tentatives si la base n'est pas encore prête. La base cible est `immobilier` et la collection est `annonces`, deux valeurs définies dans le fichier `.env`.

Le script lit le CSV avec `csv.DictReader`. Il convertit les champs numériques `id`, `surface_m2`, `chambres`, `etage` et `prix_mad` en entiers, puis transforme la colonne `meuble` en booléen (`oui` devient `True`, `non` devient `False`).

Au premier lancement, les 300 documents sont insérés avec `insert_many`, puis deux index sont créés sur `ville` et `prix_mad`. Si la collection contient déjà des données, le chargement est ignoré sauf si la variable `FORCE_RELOAD=1` est définie. Cette protection évite de dupliquer les annonces lors d'un redémarrage.

Le chargeur affiche ensuite quelques résultats de consultation : le nombre total d'annonces, le prix moyen par ville, les trois annonces les plus chères et le nombre d'appartements meublés à Rabat dont le prix est inférieur à 6 000 MAD. Sur le CSV fourni, cette dernière requête retourne 3 annonces.

## 6. Configuration et lancement

Le fichier `.env` n'est pas versionné. Le dépôt fournit un modèle `.env.example` qu'il faut copier avant le premier lancement :

```powershell
Copy-Item .env.example .env
```

Sous Linux ou macOS, la commande équivalente est `cp .env.example .env`. Les identifiants présents dans le modèle sont des valeurs de démonstration locales et peuvent être modifiés dans `.env`.

Le lancement complet se fait avec une seule commande :

```bash
cd mongo-docker-projet
docker compose up
```

Mongo Express est ensuite accessible à l'adresse `http://localhost:8081`. La connexion utilise l'utilisateur et le mot de passe définis dans `.env`. On peut choisir la base `immobilier`, puis la collection `annonces`. Quelques filtres utiles sont par exemple `{ "ville": "Rabat", "meuble": true }`, `{ "prix_mad": { "$lt": 4000 } }` et `{ "type_bien": "Villa" }`.

Pour vérifier la persistance, on peut arrêter les conteneurs avec `docker compose down`, puis les relancer avec `docker compose up -d`. Le volume `mongo_data` est conservé et le chargeur détecte que les données sont déjà présentes.

## 7. Difficultés et points de vigilance

Le principal point de vigilance concerne l'ordre de démarrage. Mongo Express peut afficher une erreur de connexion juste après le lancement de MongoDB. La politique `restart: on-failure` lui permet de redémarrer automatiquement, et le healthcheck limite ce problème. Le chargement du CSV est également conditionné à l'état healthy de MongoDB.

Le port 8081 peut être occupé par un autre service. Dans ce cas, il suffit de modifier la publication de port dans `docker-compose.yml`, par exemple avec `"8082:8081"`. Enfin, les identifiants du fichier `.env.example` ne doivent pas être utilisés tels quels pour un déploiement réel.

## 8. Conclusion

Ce mini-projet met en pratique plusieurs notions de Docker : construction d'une image personnalisée, réseau interne entre services, variables d'environnement, healthcheck, dépendances de démarrage et volume nommé. Le chargement de MongoDB est reproductible et idempotent, et Mongo Express permet de vérifier les données sans écrire de requête supplémentaire. Le projet respecte le lancement en une commande demandé dans l'énoncé.
