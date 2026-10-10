# Rapport de mini-projet Docker : application Streamlit de prédiction

**Auteure :** Fatima Zahra Bayouni  
**Date :** 10 octobre 2026

## 1. Objectif du projet

Ce mini-projet a été réalisé dans le cadre de l'exposé sur Docker. Il consiste à entraîner un modèle de Machine Learning qui estime le loyer mensuel d'un bien immobilier, puis à le servir dans une application web Streamlit. L'ensemble doit se lancer avec une seule commande Docker Compose.

Le projet utilise un jeu de données synthétiques de 300 annonces de location. Le modèle est entraîné dans un conteneur, sauvegardé dans un volume Docker, puis chargé par un second conteneur qui exécute l'application Streamlit.

## 2. Jeu de données

Le fichier `data/annonces_location.csv` contient 300 annonces générées par `generate_dataset.py` avec la graine fixe `2026`. Les colonnes sont `id`, `ville`, `quartier`, `type_bien`, `surface_m2`, `chambres`, `etage`, `meuble`, `prix_mad` et `date_publication`.

Les villes présentes sont Rabat, Kénitra, Témara, Salé et Tamesna. Les trois types de biens sont Studio, Appartement et Villa. Les données sont fictives et servent uniquement à illustrer le déploiement Docker d'un modèle de Machine Learning.

## 3. Modèle de Machine Learning

Le script `src/train.py` lit le CSV, convertit la colonne `meuble` en entier, puis sépare les variables explicatives de la cible `prix_mad`.

Les variables utilisées sont :

- variables catégorielles : `ville`, `quartier` et `type_bien`, encodées avec `OneHotEncoder` ;
- variables numériques : `surface_m2`, `chambres`, `etage` et `meuble`.

Le jeu de données est découpé en 80 % pour l'entraînement et 20 % pour le test, avec `random_state=42`. Le modèle est un `RandomForestRegressor` de 200 arbres. Le prétraitement et le modèle sont regroupés dans un `Pipeline` scikit-learn, ce qui garantit que les mêmes transformations sont appliquées au moment de la prédiction.

Le script calcule ensuite l'erreur absolue moyenne et le score R² sur le jeu de test, sauvegarde le modèle dans `model.joblib`, sauvegarde les métadonnées dans `meta.json` et copie les données dans `dataset.csv` pour l'onglet de visualisation. Le README du projet indique un résultat de MAE d'environ 595 MAD et un score R² d'environ 0,95.

Le script enregistre aussi dans `meta.json` les quartiers disponibles par ville, les types de biens, les bornes de surface et de prix, le prix moyen par ville et l'importance regroupée des variables. L'application peut ainsi construire ses listes déroulantes et ses graphiques sans relire le CSV d'origine.

## 4. Architecture Docker

Le fichier `docker-compose.yml` définit deux services construits à partir du même Dockerfile.

| Service | Rôle |
|---|---|
| `trainer` | Exécute `src/train.py`, écrit le modèle dans le volume `model_data`, puis s'arrête |
| `app` | Exécute l'application Streamlit sur le port 8501 et lit le modèle dans le volume |

Le service `app` dépend du service `trainer` avec la condition `service_completed_successfully`. Il ne démarre donc qu'après la fin réussie de l'entraînement. Le volume `model_data` est monté sur `/models` dans les deux conteneurs : le trainer y écrit et l'application le lit en lecture seule.

L'application possède un healthcheck qui interroge `http://localhost:8501/_stcore/health`. Le service `app` redémarre automatiquement sauf en cas d'arrêt manuel. Le fichier `.streamlit/config.toml` définit le thème clair et la couleur principale bleue.

## 5. Dockerfile

Le Dockerfile utilise l'image `python:3.11-slim`. Il désactive la génération des fichiers `.pyc` et active l'affichage immédiat des logs Python avec `PYTHONDONTWRITEBYTECODE` et `PYTHONUNBUFFERED`.

Les dépendances de `requirements.txt` sont installées avant la copie du code, ce qui permet de réutiliser le cache Docker. Le Dockerfile copie ensuite le dossier `.streamlit/` pour le thème et le dossier `src/` pour les scripts. Il expose le port 8501 et lance Streamlit avec `streamlit run src/app.py --server.port=8501 --server.address=0.0.0.0`. Le fichier `.dockerignore` exclut notamment `.git`, les caches Python, les modèles, les données et les fichiers `.env`.

## 6. Fonctionnement de l'application

L'application Streamlit commence par charger le modèle, les métadonnées et le jeu de données depuis le volume. Si le modèle est absent, elle affiche un message qui invite à lancer `docker compose up` pour démarrer le service trainer.

La barre latérale permet de choisir la ville, le quartier, le type de bien, la surface, le nombre de chambres, l'étage et l'état meublé. Chaque modification relance immédiatement la prédiction.

L'application comporte trois onglets :

1. **Estimation** : loyer estimé, fourchette basée sur la MAE, prix au m², écart avec la moyenne de la ville et courbe du loyer selon la surface.
2. **Le modèle** : MAE, score R², nombre d'annonces d'entraînement et de test, importance des variables et explication du rôle des services Docker.
3. **Les données** : nuage de points des annonces par ville, position du bien décrit et tableau détaillé.

## 7. Persistance et lancement

Le volume `model_data` conserve le modèle après un `docker compose down`. Au lancement suivant, le trainer détecte que `model.joblib` existe déjà et ignore l'entraînement, sauf si `FORCE_RETRAIN=1` est défini. Pour forcer un nouvel entraînement sous PowerShell, on peut utiliser :

```powershell
$env:FORCE_RETRAIN=1
docker compose up
```

Le lancement normal se fait avec :

```bash
cd streamlit-docker-projet
docker compose up
```

L'application est ensuite disponible à l'adresse `http://localhost:8501`. Pour repartir d'un volume vide, il faut utiliser `docker compose down -v`, puis relancer la construction avec `docker compose up --build`.

## 8. Limites et conclusion

Les données étant synthétiques, le modèle ne reflète pas le marché immobilier réel. Son intérêt principal est de montrer comment entraîner un modèle dans un conteneur, partager un volume entre deux services et servir une application web avec Docker Compose.

Le projet met en pratique la construction d'une image personnalisée, l'utilisation d'un volume nommé, les dépendances entre services, le healthcheck et la persistance d'un modèle. L'application Streamlit rend le modèle facile à tester et à expliquer pendant la démonstration.
