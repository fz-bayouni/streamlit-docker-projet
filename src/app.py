"""Application Streamlit : estimation du loyer mensuel d'un bien (modèle scikit-learn)."""
import json
import os

import joblib
import pandas as pd
import streamlit as st

MODEL_DIR = os.environ.get("MODEL_DIR", "models")

st.set_page_config(page_title="Estimation de loyer", page_icon="🏠", layout="wide")


@st.cache_resource
def charger():
    model = joblib.load(os.path.join(MODEL_DIR, "model.joblib"))
    with open(os.path.join(MODEL_DIR, "meta.json"), encoding="utf-8") as f:
        return model, json.load(f)


def mad(v):
    return f"{v:,.0f}".replace(",", " ") + " MAD"


try:
    model, meta = charger()
except FileNotFoundError:
    st.error("Modèle introuvable. Lancez d'abord le service « trainer » : docker compose up")
    st.stop()

st.title("🏠 Estimation du loyer mensuel")
st.caption("Application Streamlit conteneurisée avec Docker · modèle Random Forest (scikit-learn)")

# ---- Formulaire (barre latérale) ----
st.sidebar.header("Caractéristiques du bien")
ville = st.sidebar.selectbox("Ville", list(meta["quartiers"]))
quartier = st.sidebar.selectbox("Quartier", meta["quartiers"][ville])
type_bien = st.sidebar.selectbox("Type de bien", meta["types"])
smin, smax = meta["surface"]
surface = st.sidebar.slider("Surface (m²)", smin, smax, 70)
chambres = st.sidebar.number_input("Chambres", 0, 6, 2)
etage = st.sidebar.number_input("Étage", 0, 10, 2)
meuble = st.sidebar.checkbox("Meublé")
estimer = st.sidebar.button("Estimer le loyer", type="primary", use_container_width=True)

# ---- Prédiction ----
tab1, tab2, tab3 = st.tabs(["Prédiction", "Performance du modèle", "Prix moyens par ville"])

with tab1:
    if estimer:
        X = pd.DataFrame([{
            "ville": ville, "quartier": quartier, "type_bien": type_bien,
            "surface_m2": surface, "chambres": chambres, "etage": etage, "meuble": int(meuble),
        }])
        prix = float(model.predict(X)[0])
        c1, c2 = st.columns(2)
        c1.metric("Loyer estimé", mad(prix) + " / mois")
        c2.metric("Fourchette indicative", f"{mad(max(prix - meta['mae'], 0))} à {mad(prix + meta['mae'])}")
        st.success(f"{type_bien} de {surface} m² à {quartier} ({ville})")
    else:
        st.info("Renseignez les caractéristiques à gauche puis cliquez sur « Estimer le loyer ».")

with tab2:
    c1, c2, c3 = st.columns(3)
    c1.metric("Erreur moyenne (MAE)", mad(meta["mae"]))
    c2.metric("Score R²", f"{meta['r2']:.2f}")
    c3.metric("Données train / test", f"{meta['n_train']} / {meta['n_test']}")
    st.caption(f"Modèle entraîné le {meta['trained_at']} · scikit-learn {meta['sklearn_version']}")
    st.warning("Données synthétiques : ce modèle illustre Docker, il ne reflète pas le vrai marché.")

with tab3:
    st.bar_chart(pd.Series(meta["prix_moyen_par_ville"], name="Loyer moyen (MAD)"))
