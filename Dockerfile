# Image de départ : Python léger
FROM python:3.11-slim

# Pas de fichiers .pyc, logs affichés immédiatement
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Dossier de travail dans l'image
WORKDIR /app

# Dépendances d'abord (meilleur usage du cache Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis notre code et le thème de l'application
COPY .streamlit/ ./.streamlit/
COPY src/ ./src/

# Port de Streamlit
EXPOSE 8501

# Commande par défaut : lancer l'application
CMD ["streamlit", "run", "src/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
