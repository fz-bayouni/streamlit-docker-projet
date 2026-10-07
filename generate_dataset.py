"""Génère le jeu de données SYNTHÉTIQUE (annonces de location au Maroc) -> data/annonces_location.csv
Usage : python generate_dataset.py   (graine fixe : résultat reproductible)"""
import csv
import random
from datetime import date, timedelta

random.seed(2026)
VILLES = {  # ville: (quartiers, prix de base MAD/m2)
    "Rabat": (["Agdal", "Hassan", "Océan", "Souissi", "Yacoub El Mansour"], 85),
    "Salé": (["Hay Karima", "Tabriquet", "Bettana", "Sala Al Jadida"], 55),
    "Témara": (["Hay Nahda", "Harhoura", "Massira", "Ain Attig"], 60),
    "Tamesna": (["Tamesna Centre", "Les Jardins", "Hay Salam"], 45),
    "Kénitra": (["Centre-ville", "Bir Rami", "Ouled Oujih", "Val Fleuri"], 50),
}
TYPES = {"Studio": (25, 40, 1), "Appartement": (45, 130, 0), "Villa": (140, 300, 0)}
rows = []
for i in range(1, 301):
    ville = random.choice(list(VILLES))
    quartiers, base = VILLES[ville]
    type_bien = random.choices(list(TYPES), weights=[25, 65, 10])[0]
    smin, smax, _ = TYPES[type_bien]
    surface = random.randint(smin, smax)
    chambres = 0 if type_bien == "Studio" else max(1, min(5, surface // 35))
    etage = 0 if type_bien == "Villa" else random.randint(0, 7)
    meuble = random.random() < 0.35
    prix = surface * base * random.uniform(0.8, 1.25) * (1.15 if meuble else 1) * (1.3 if type_bien == "Villa" else 1)
    rows.append({
        "id": i, "ville": ville, "quartier": random.choice(quartiers), "type_bien": type_bien,
        "surface_m2": surface, "chambres": chambres, "etage": etage,
        "meuble": "oui" if meuble else "non", "prix_mad": int(round(prix, -1)),
        "date_publication": (date(2026, 9, 1) + timedelta(days=random.randint(0, 29))).isoformat(),
    })
with open("data/annonces_location.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(len(rows), "lignes écrites")
