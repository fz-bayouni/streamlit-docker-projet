# Mini-projet Docker : application Streamlit de prédiction (Machine Learning)

**Auteure :** Fatima Zahra Bayouni · 2ème année Intelligence Artificielle – Option Big Data

Une application web Streamlit qui estime le **loyer mensuel** d'un bien à partir de ses caractéristiques, avec un modèle scikit-learn entraîné dans un conteneur. Tout se lance avec **une seule commande**.

## Jeu de données

`data/annonces_location.csv` : 300 annonces de location (Rabat, Salé, Témara, Tamesna, Kénitra).
Colonnes : `id, ville, quartier, type_bien, surface_m2, chambres, etage, meuble, prix_mad, date_publication`.

> Les données sont **synthétiques** : générées par `generate_dataset.py` (graine fixe, résultat reproductible). Le modèle illustre Docker, il ne reflète pas le vrai marché immobilier.

## Le modèle

- Cible : `prix_mad` (régression)
- Variables : ville, quartier, type de bien (encodage One-Hot), surface, chambres, étage, meublé
- Algorithme : Random Forest (200 arbres), 80 % entraînement / 20 % test
- Résultat sur le jeu de test : MAE ≈ 595 MAD, R² ≈ 0,95

## Architecture

| Service | Image | Rôle |
|---|---|---|
| `trainer` | construite par notre **Dockerfile** | Entraîne le modèle, l'écrit dans le volume **`model_data`**, puis s'arrête |
| `app` | la même image (Dockerfile) | Application Streamlit (port **8501**) : lit le modèle dans le volume et prédit |

Ordre de démarrage : `trainer` (terminé avec succès) → `app`.
Les deux services partagent le volume `model_data` : c'est ce qui assure la **persistance du modèle**.

```
streamlit-docker-projet/
├── docker-compose.yml
├── Dockerfile            # écrit par moi (FROM, WORKDIR, COPY, RUN, EXPOSE, CMD)
├── .dockerignore
├── requirements.txt
├── generate_dataset.py   # génère le CSV synthétique
├── data/annonces_location.csv
└── src/
    ├── train.py          # entraînement + sauvegarde du modèle
    └── app.py            # application Streamlit
```

## Prérequis

Docker Desktop installé et démarré. Vérifier : `docker --version` et `docker compose version`.

## Lancement

```bash
cd streamlit-docker-projet
docker compose up
```

Au premier lancement, Docker construit l'image (quelques minutes) puis le `trainer` affiche
`MAE = ... | R2 = ...` et s'arrête (`Exited (0)` : normal). Ensuite ouvrir **http://localhost:8501**.

## Utiliser l'application

1. Choisir la ville, le quartier, le type de bien, la surface, etc. dans la barre latérale
2. Cliquer sur **Estimer le loyer** : le loyer estimé et une fourchette s'affichent
3. Onglet **Performance du modèle** : MAE, R², taille des jeux d'entraînement et de test
4. Onglet **Prix moyens par ville** : graphique des loyers moyens

## Vérifier la persistance (volume)

```bash
docker compose down        # supprime les conteneurs, le volume reste
docker compose up          # le trainer détecte le modèle existant : pas de ré-entraînement
docker volume ls           # on voit le volume ..._model_data
```

Pour forcer un nouvel entraînement (par exemple après avoir changé le CSV) :

```bash
FORCE_RETRAIN=1 docker compose up          # Linux / macOS / Git Bash
$env:FORCE_RETRAIN=1; docker compose up    # PowerShell
```

## Commandes utiles

| Commande | Effet |
|---|---|
| `docker compose up -d` | Lance en arrière-plan |
| `docker compose ps -a` | État des services (`trainer` : *Exited (0)* = normal) |
| `docker compose logs trainer` | Résultat de l'entraînement |
| `docker compose logs -f app` | Logs de l'application |
| `docker compose down` | Arrête tout (garde le modèle) |
| `docker compose down -v` | Arrête tout **et supprime le volume** (repart de zéro) |
| `docker compose up --build` | Reconstruit l'image après modification du code |

## Problèmes fréquents

- **Port 8501 déjà utilisé** : changer `"8501:8501"` en `"8502:8501"` dans `docker-compose.yml`, puis ouvrir http://localhost:8502.
- **« Modèle introuvable » dans l'application** : le `trainer` a échoué. Voir `docker compose logs trainer`.
- **`Virtualization support not detected`** : activer la virtualisation dans le BIOS et installer/mettre à jour WSL 2 (`wsl --install`, `wsl --update`).
