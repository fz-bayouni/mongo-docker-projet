# Image de depart : Python leger
FROM python:3.11-slim

# Dossier de travail dans l'image
WORKDIR /app

# On installe d'abord les dependances (meilleur usage du cache Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# On copie ensuite notre script
COPY loader.py .

# Commande lancee au demarrage du conteneur
CMD ["python", "loader.py"]
