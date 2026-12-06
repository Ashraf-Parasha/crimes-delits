"""Étape 3 : carte interactive autonome (un seul fichier HTML, Leaflet intégré).

Chaque commune de 5 000 habitants et plus est un cercle coloré selon son taux, ou selon
l'écart à ce que sa densité laisse attendre ; un second calque colore les départements.
Lancer après crimes.py.
"""
import base64
import json

import numpy as np
import pandas as pd

from crimes import TYPES, VARIABLES

TYPES_COURTS = list(TYPES.values())


def centres():
    """Centre approximatif de chaque commune : moyenne des sommets de son plus grand contour."""
    out = {}
    for f in json.load(open("donnees/communes.geojson"))["features"]:
        g = f["geometry"]
        if not g:
            continue
        anneaux = [p[0] for p in g["coordinates"]] if g["type"] == "MultiPolygon" else [g["coordinates"][0]]
        a = np.array(max(anneaux, key=len))
        out[f["properties"]["code"]] = (f["properties"]["nom"], a[:, 1].mean(), a[:, 0].mean())
    return out


def charte_css():
    """Charte web commune aux cartes, police Inter intégrée en base64 (aucun appel réseau)."""
    police = base64.b64encode(open("charte/inter-latin-wght-normal.woff2", "rb").read()).decode()
    return open("charte/carte-ash.css", encoding="utf-8").read().replace("__INTER_WOFF2__", police)


def main():
    df = pd.read_csv("tables/communes.csv", dtype={"code": str}).set_index("code")
    dep = pd.read_csv("tables/departements.csv", dtype={"dep": str}).set_index("dep")
    res = json.load(open("results.json"))
    geo = centres()

    # Taux attendu d'après la densité seule : droite de régression de log(taux) sur log(densité)
    for t in TYPES_COURTS:
        ok = df[t] > 0
        pente, cst = np.polyfit(df.loc[ok, "log_densite"], np.log(df.loc[ok, t]), 1)
        df["ratio " + t] = df[t] / np.exp(cst + pente * df.log_densite)

    communes, absentes = [], 0
    for code, c in df.iterrows():
        if code not in geo:
            absentes += 1
            continue
        nom, lat, lon = geo[code]
        val = lambda x, n: None if pd.isna(x) else round(float(x), n)
        communes.append([round(lat, 4), round(lon, 4), nom, code[:2], int(c.population)]
                        + [val(c[t], 2) for t in TYPES_COURTS]
                        + [val(c["ratio " + t], 2) for t in TYPES_COURTS]
                        + [val(c.densite, 0), val(c.revenu, 0), val(c.pauvrete, 1), val(c.chomage, 1),
                           val(c.jeunes, 1), val(c.hlm, 1), val(c.secondaires, 1)])
    departements = {d: [None if pd.isna(dep.loc[d, t]) else float(dep.loc[d, t]) for t in TYPES_COURTS]
                    for d in dep.index}
    partielle = {t: [round(res["correlation_partielle"][v][t], 2) for v in VARIABLES if v != "log_densite"]
                 for t in TYPES_COURTS}

    contours = json.load(open("donnees/departements.geojson"))
    arrondir = lambda c: [round(c[0], 3), round(c[1], 3)] if isinstance(c[0], float) else [arrondir(x) for x in c]
    for f in contours["features"]:
        f["geometry"]["coordinates"] = arrondir(f["geometry"]["coordinates"])

    remplacer = {
        "__COMMUNES__": communes, "__DEPARTEMENTS__": departements, "__CONTOURS__": contours,
        "__TYPES__": TYPES_COURTS, "__PARTIELLE__": partielle,
        "__VARIABLES__": [l for v, l in VARIABLES.items() if v != "log_densite"],
    }
    page = open("carte_modele.html", encoding="utf-8").read()
    for cle, valeur in remplacer.items():
        page = page.replace(cle, json.dumps(valeur, ensure_ascii=False, separators=(",", ":")))
    page = (page.replace("__CHARTE_CSS__", charte_css())
                .replace("__CHARTE_JS__", open("charte/carte-ash.js", encoding="utf-8").read())
                .replace("__LEAFLET_CSS__", open("vendor/leaflet.css").read())     # Leaflet 1.9.4 intégré :
                .replace("__LEAFLET_JS__", open("vendor/leaflet.js").read()))      # la page marche hors ligne
    open("carte_crimes_delits.html", "w", encoding="utf-8").write(page)
    print(f"carte_crimes_delits.html : {len(communes)} communes ({absentes} sans contour), {len(page) / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
