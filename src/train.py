"""Entraîne un modèle de prédiction de loyer et le sauvegarde dans MODEL_DIR."""
import json
import os
from datetime import datetime, timezone

import joblib
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

DATA_FILE = os.environ.get("DATA_FILE", "data/annonces_location.csv")
MODEL_DIR = os.environ.get("MODEL_DIR", "models")
FORCE = os.environ.get("FORCE_RETRAIN", "0") == "1"

CAT = ["ville", "quartier", "type_bien"]
NUM = ["surface_m2", "chambres", "etage", "meuble"]
TARGET = "prix_mad"

model_path = os.path.join(MODEL_DIR, "model.joblib")
meta_path = os.path.join(MODEL_DIR, "meta.json")

if os.path.exists(model_path) and not FORCE:
    print(f"[train] Modèle déjà présent dans {MODEL_DIR} : entraînement ignoré (FORCE_RETRAIN=1 pour refaire).")
    raise SystemExit(0)

os.makedirs(MODEL_DIR, exist_ok=True)
df = pd.read_csv(DATA_FILE)
raw = df.copy()
df["meuble"] = (df["meuble"] == "oui").astype(int)
print(f"[train] {len(df)} lignes lues depuis {DATA_FILE}")

X, y = df[CAT + NUM], df[TARGET]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = Pipeline([
    ("prep", ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CAT)], remainder="passthrough")),
    ("rf", RandomForestRegressor(n_estimators=200, random_state=42)),
])
model.fit(X_train, y_train)

pred = model.predict(X_test)
mae, r2 = float(mean_absolute_error(y_test, pred)), float(r2_score(y_test, pred))
print(f"[train] MAE = {mae:.0f} MAD | R2 = {r2:.3f}")

joblib.dump(model, model_path)
raw.to_csv(os.path.join(MODEL_DIR, "dataset.csv"), index=False)  # utilisé par l'onglet « Les données »

# Importance de chaque variable (les colonnes One-Hot d'une même variable sont regroupées)
importances = {}
for nom, v in zip(model.named_steps["prep"].get_feature_names_out(), model.named_steps["rf"].feature_importances_):
    base = nom.split("__", 1)[1]
    cle = next((c for c in CAT if base.startswith(c + "_")), base)
    importances[cle] = importances.get(cle, 0.0) + float(v)
meta = {
    "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "sklearn_version": sklearn.__version__,
    "n_train": int(len(X_train)), "n_test": int(len(X_test)),
    "mae": mae, "r2": r2,
    "quartiers": {v: sorted(g["quartier"].unique().tolist()) for v, g in df.groupby("ville")},
    "types": sorted(df["type_bien"].unique().tolist()),
    "surface": [int(df["surface_m2"].min()), int(df["surface_m2"].max())],
    "prix_min": int(df[TARGET].min()), "prix_max": int(df[TARGET].max()),
    "prix_moyen_global": round(float(df[TARGET].mean())),
    "importances": importances,
    "prix_moyen_par_ville": {k: round(v) for k, v in df.groupby("ville")[TARGET].mean().sort_values(ascending=False).items()},
}
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print(f"[train] Modèle sauvegardé : {model_path}")
