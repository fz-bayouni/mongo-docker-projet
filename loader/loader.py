"""Charge un fichier CSV dans MongoDB, puis affiche quelques requêtes de consultation."""
import csv
import os
import sys
import time

from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

URI = os.environ["MONGO_URI"]
DB = os.environ.get("MONGO_DB", "immobilier")
COLLECTION = os.environ.get("MONGO_COLLECTION", "annonces")
CSV_FILE = os.environ.get("CSV_FILE", "/data/annonces_location.csv")
FORCE_RELOAD = os.environ.get("FORCE_RELOAD", "0") == "1"

INT_FIELDS = {"id", "surface_m2", "chambres", "etage", "prix_mad"}


def connect(retries=20):
    """Attend que MongoDB réponde."""
    for i in range(1, retries + 1):
        try:
            client = MongoClient(URI, serverSelectionTimeoutMS=3000)
            client.admin.command("ping")
            print(f"[loader] Connecté à MongoDB (tentative {i})")
            return client
        except PyMongoError:
            print(f"[loader] MongoDB pas prêt, nouvelle tentative ({i}/{retries})...")
            time.sleep(3)
    sys.exit("[loader] Impossible de se connecter à MongoDB")


def read_csv(path):
    docs = []
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            for k, v in row.items():
                if k in INT_FIELDS:
                    row[k] = int(v)
                elif k == "meuble":
                    row[k] = v.strip().lower() == "oui"
            docs.append(row)
    return docs


def main():
    client = connect()
    col = client[DB][COLLECTION]

    if col.count_documents({}) > 0 and not FORCE_RELOAD:
        print(f"[loader] La collection '{COLLECTION}' contient déjà des données : chargement ignoré.")
    else:
        if FORCE_RELOAD:
            col.drop()
        docs = read_csv(CSV_FILE)
        col.insert_many(docs)
        col.create_index([("ville", ASCENDING)])
        col.create_index([("prix_mad", ASCENDING)])
        print(f"[loader] {len(docs)} documents insérés dans {DB}.{COLLECTION}")

    # ---- Consultation : quelques requêtes d'exemple ----
    print("\n=== Nombre total d'annonces ===")
    print(col.count_documents({}))

    print("\n=== Prix moyen par ville (MAD/mois) ===")
    for r in col.aggregate([
        {"$group": {"_id": "$ville", "prix_moyen": {"$avg": "$prix_mad"}, "nb": {"$sum": 1}}},
        {"$sort": {"prix_moyen": -1}},
    ]):
        print(f"{r['_id']:<10} {r['prix_moyen']:>8.0f} MAD  ({r['nb']} annonces)")

    print("\n=== 3 annonces les plus chères ===")
    champs = {"_id": 0, "ville": 1, "quartier": 1, "type_bien": 1, "surface_m2": 1, "prix_mad": 1}
    for d in col.find({}, champs).sort("prix_mad", -1).limit(3):
        print(d)

    print("\n=== Appartements meublés à Rabat de moins de 6000 MAD ===")
    q = {"ville": "Rabat", "type_bien": "Appartement", "meuble": True, "prix_mad": {"$lt": 6000}}
    print(col.count_documents(q), "résultat(s)")

    print("\n[loader] Terminé. Ouvrez http://localhost:8081 pour consulter les données.")


if __name__ == "__main__":
    main()
