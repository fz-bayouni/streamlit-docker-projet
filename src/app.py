"""Application Streamlit : estimation du loyer mensuel d'un bien (modèle scikit-learn)."""
import json
import os

import altair as alt
import joblib
import pandas as pd
import streamlit as st

MODEL_DIR = os.environ.get("MODEL_DIR", "models")
COBALT, SKY, NAVY = "#1D4ED8", "#0EA5E9", "#0B1F3A"
VILLE_COLORS = ["#1E3A8A", "#1D4ED8", "#3B82F6", "#0EA5E9", "#93C5FD"]
NOMS = {"surface_m2": "Surface", "ville": "Ville", "quartier": "Quartier", "type_bien": "Type de bien",
        "chambres": "Chambres", "etage": "Étage", "meuble": "Meublé"}

st.set_page_config(page_title="Estimation de loyer", page_icon="🏠", layout="wide")

st.markdown("""<style>
.block-container{padding-top:2.4rem;max-width:1180px}
[data-testid="stSidebar"]{background:#EAF2FD;border-right:1px solid #D3E3FA}
footer,#MainMenu{visibility:hidden}
h1.titre{font-size:2.7rem;line-height:1.05;letter-spacing:-.025em;font-weight:800;color:#0B1F3A;margin:0 0 .5rem;padding:0}
p.intro{color:#4A5D78;font-size:1.05rem;max-width:62ch;margin:0 0 1.6rem}
.panneau{background:#1D4ED8;color:#fff;border-radius:20px;padding:1.9rem 2.1rem 1.6rem}
.panneau .legende{font-size:.95rem;opacity:.85}
.panneau .montant{font-size:4.4rem;font-weight:800;letter-spacing:-.035em;line-height:1.05;font-variant-numeric:tabular-nums}
.panneau .unite{font-size:1.15rem;font-weight:600;opacity:.85;margin-left:.5rem;letter-spacing:0}
.panneau .fourchette{margin-top:.9rem;font-size:1rem}
.panneau .piste{position:relative;height:8px;background:rgba(255,255,255,.28);border-radius:6px;margin:1.1rem 0 .45rem}
.panneau .piste span{position:absolute;top:-2px;bottom:-2px;background:#fff;border-radius:6px}
.panneau .bornes{display:flex;justify-content:space-between;font-size:.82rem;opacity:.85}
.ligne{display:flex;justify-content:space-between;gap:1rem;padding:.8rem 0;border-bottom:1px solid #D3E3FA;color:#0B1F3A}
.ligne span:first-child{color:#4A5D78}
.ligne b{font-variant-numeric:tabular-nums;text-align:right}
.chiffre{font-size:2.2rem;font-weight:800;color:#1D4ED8;letter-spacing:-.02em;line-height:1.1;font-variant-numeric:tabular-nums}
.legende-chiffre{color:#4A5D78;font-size:.92rem}
.flux{display:flex;gap:.7rem;flex-wrap:wrap;margin:.4rem 0 1.2rem}
.flux div{flex:1;min-width:170px;background:#EAF2FD;border-radius:12px;padding:.9rem 1.1rem;color:#0B1F3A;font-size:.92rem}
.flux b{display:block;font-size:1rem;margin-bottom:.15rem}
[data-testid="stTabs"] button[role="tab"]{font-size:1rem;font-weight:600}
@media (max-width:640px){.panneau .montant{font-size:3rem}h1.titre{font-size:2rem}}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def charger():
    model = joblib.load(os.path.join(MODEL_DIR, "model.joblib"))
    with open(os.path.join(MODEL_DIR, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    chemin = os.path.join(MODEL_DIR, "dataset.csv")
    data = pd.read_csv(chemin) if os.path.exists(chemin) else None
    return model, meta, data


def mad(v):
    return f"{v:,.0f}".replace(",", "\u202f") + "\u00a0MAD"


def ligne(nom, valeur):
    return f'<div class="ligne"><span>{nom}</span><b>{valeur}</b></div>'


try:
    model, meta, data = charger()
except FileNotFoundError:
    st.error("Le modèle est introuvable. Lancez `docker compose up` pour démarrer le service « trainer » : il crée le modèle.")
    st.stop()

# ---------------- Barre latérale : le bien ----------------
with st.sidebar:
    st.markdown("### Décrivez le bien")
    ville = st.selectbox("Ville", list(meta["quartiers"]))
    quartier = st.selectbox("Quartier", meta["quartiers"][ville])
    type_bien = st.selectbox("Type de bien", meta["types"])
    smin, smax = meta["surface"]
    surface = st.slider("Surface (m²)", smin, smax, 70)
    c1, c2 = st.columns(2)
    chambres = c1.number_input("Chambres", 0, 6, 2)
    etage = c2.number_input("Étage", 0, 10, 2)
    meuble = st.toggle("Meublé")
    st.caption("L'estimation se met à jour à chaque modification.")

bien = {"ville": ville, "quartier": quartier, "type_bien": type_bien,
        "surface_m2": surface, "chambres": chambres, "etage": etage, "meuble": int(meuble)}
prix = float(model.predict(pd.DataFrame([bien]))[0])
bas, haut = max(prix - meta["mae"], 0), prix + meta["mae"]

# ---------------- En-tête ----------------
st.markdown('<h1 class="titre">Combien vaut ce loyer ?</h1>'
            '<p class="intro">Décrivez un bien dans la colonne de gauche, l\'estimation apparaît aussitôt. '
            'Elle vient d\'un modèle de Machine Learning entraîné et servi dans des conteneurs Docker.</p>',
            unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Estimation", "Le modèle", "Les données"])

# ---------------- Onglet 1 : estimation ----------------
with tab1:
    gauche, droite = st.columns([5, 4], gap="large")
    with gauche:
        piste = ""
        if "prix_min" in meta:
            pmin, pmax = meta["prix_min"], meta["prix_max"]
            g = max(0.0, min(100.0, (bas - pmin) / (pmax - pmin) * 100))
            larg = max(2.0, min(100.0 - g, (haut - bas) / (pmax - pmin) * 100))
            piste = (f'<div class="piste"><span style="left:{g:.1f}%;width:{larg:.1f}%"></span></div>'
                     f'<div class="bornes"><span>{mad(pmin)}</span><span>Position sur l\'ensemble des annonces</span><span>{mad(pmax)}</span></div>')
        st.markdown(
            '<div class="panneau"><div class="legende">Loyer mensuel estimé</div>'
            f'<div class="montant">{f"{prix:,.0f}".replace(",", chr(0x202f))}<span class="unite">MAD / mois</span></div>'
            f'<div class="fourchette">Entre {mad(bas)} et {mad(haut)}</div>{piste}</div>',
            unsafe_allow_html=True)
    with droite:
        moy = meta["prix_moyen_par_ville"].get(ville)
        ecart = f"{(prix / moy - 1) * 100:+.0f}\u202f%".replace("-", "−") if moy else "n/d"
        st.markdown(
            ligne("Bien", f"{type_bien}, {surface} m²")
            + ligne("Adresse", f"{quartier}, {ville}")
            + ligne("Prix au m²", f"{prix / surface:,.0f}".replace(",", "\u202f") + "\u00a0MAD")
            + ligne(f"Écart avec la moyenne de {ville}", ecart)
            + ligne("Marge d'erreur du modèle", f"± {mad(meta['mae'])}"),
            unsafe_allow_html=True)

    st.markdown("#### Le loyer selon la surface")
    st.caption("Mêmes caractéristiques, seule la surface change. Le point indique votre bien.")
    surfaces = list(range(smin, smax + 1, 4))
    courbe = pd.DataFrame({"Surface (m²)": surfaces,
                           "Loyer estimé (MAD)": model.predict(pd.DataFrame([{**bien, "surface_m2": s} for s in surfaces]))})
    ligne_c = alt.Chart(courbe).mark_line(color=COBALT, strokeWidth=3, interpolate="monotone").encode(
        x=alt.X("Surface (m²):Q"), y=alt.Y("Loyer estimé (MAD):Q"))
    point = alt.Chart(pd.DataFrame({"Surface (m²)": [surface], "Loyer estimé (MAD)": [prix]})).mark_point(
        filled=True, size=220, color=SKY, stroke="white", strokeWidth=2).encode(x="Surface (m²):Q", y="Loyer estimé (MAD):Q")
    st.altair_chart((ligne_c + point).properties(height=300))

# ---------------- Onglet 2 : le modèle ----------------
with tab2:
    cols = st.columns(4)
    for col, (val, lab) in zip(cols, [(mad(meta["mae"]), "erreur moyenne sur les données de test"),
                                      (f"{meta['r2']:.2f}", "score R² (1 = parfait)"),
                                      (str(meta["n_train"]), "annonces pour entraîner"),
                                      (str(meta["n_test"]), "annonces pour tester")]):
        col.markdown(f'<div class="chiffre">{val}</div><div class="legende-chiffre">{lab}</div>', unsafe_allow_html=True)
    st.caption(f"Random Forest entraîné le {meta['trained_at']} avec scikit-learn {meta['sklearn_version']}.")

    if meta.get("importances"):
        st.markdown("#### Ce qui compte le plus pour le prix")
        imp = pd.DataFrame({"Variable": [NOMS.get(k, k) for k in meta["importances"]],
                            "Importance": list(meta["importances"].values())})
        st.altair_chart(alt.Chart(imp).mark_bar(color=COBALT, cornerRadiusEnd=4).encode(
            x=alt.X("Importance:Q", axis=alt.Axis(format="%")), y=alt.Y("Variable:N", sort="-x", title=None)).properties(height=260))

    st.markdown("#### Comment Docker fait tourner cette page")
    st.markdown('<div class="flux">'
                '<div><b>Service trainer</b>Entraîne le modèle et l\'écrit dans le volume, puis s\'arrête.</div>'
                '<div><b>Volume model_data</b>Conserve le modèle, même après docker compose down.</div>'
                '<div><b>Service app</b>Charge le modèle et répond ici, sur le port 8501.</div></div>', unsafe_allow_html=True)
    st.info("Les données sont synthétiques : ce modèle illustre Docker, il ne reflète pas le vrai marché immobilier.")

# ---------------- Onglet 3 : les données ----------------
with tab3:
    if data is None:
        st.info("Le jeu de données n'est pas disponible. Relancez l'entraînement : `docker compose down -v` puis `docker compose up`.")
    else:
        villes = sorted(data["ville"].unique())
        choix = st.multiselect("Villes affichées", villes, default=villes)
        vue = data[data["ville"].isin(choix)]
        nuage = alt.Chart(vue).mark_circle(size=60, opacity=.65).encode(
            x=alt.X("surface_m2:Q", title="Surface (m²)"), y=alt.Y("prix_mad:Q", title="Loyer (MAD)"),
            color=alt.Color("ville:N", title="Ville", scale=alt.Scale(domain=villes, range=VILLE_COLORS[:len(villes)])),
            tooltip=["ville", "quartier", "type_bien", "surface_m2", "prix_mad"])
        vous = alt.Chart(pd.DataFrame({"surface_m2": [surface], "prix_mad": [prix]})).mark_point(
            shape="diamond", filled=True, size=320, color=NAVY, stroke="white", strokeWidth=2).encode(x="surface_m2:Q", y="prix_mad:Q")
        st.altair_chart((nuage + vous).properties(height=380))
        st.caption(f"{len(vue)} annonces affichées. Le losange foncé est votre bien.")
        with st.expander("Voir le tableau"):
            st.dataframe(vue.drop(columns=["id"]), hide_index=True)
