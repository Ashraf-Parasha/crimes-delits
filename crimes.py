"""Étape 2 : construire la table des communes et mesurer les corrélations.

Une ligne par commune de métropole d'au moins 5 000 habitants : taux de chaque type
d'infraction (moyenne 2023-2025, pour 1 000 habitants) et six indicateurs INSEE.
Sorties : results.json, tables/, rapport/donnees/.
"""
import json
import os

import numpy as np
import pandas as pd

# Types d'infraction retenus (diffusés pour plus de 84 % des communes de 5 000 habitants et plus)
TYPES = {
    "Cambriolages de logement": "Cambriolages",
    "Vols sans violence contre des personnes": "Vols sans violence",
    "Vols dans les véhicules": "Vols dans les véhicules",
    "Destructions et dégradations volontaires": "Dégradations",
    "Violences physiques hors cadre familial": "Violences hors famille",
    "Violences physiques intrafamiliales": "Violences intrafamiliales",
    "Usage de stupéfiants": "Usage de stupéfiants",
    "Escroqueries et fraudes aux moyens de paiement": "Escroqueries",
}
VARIABLES = {  # colonne : libellé
    "log_densite": "Densité (log)",
    "revenu": "Revenu médian",
    "pauvrete": "Taux de pauvreté",
    "chomage": "Taux de chômage",
    "jeunes": "Part des 15-29 ans",
    "hlm": "Part de logements sociaux",
    "secondaires": "Part de résidences secondaires",
}
ANNEES = [2023, 2024, 2025]
SEUIL = 5000


def lire(nom, colonnes):
    t = pd.read_csv("donnees/" + nom, sep=";", usecols=["CODGEO"] + colonnes, dtype=str)
    for col in colonnes:  # « s » = secret statistique ; certaines valeurs ont une virgule décimale
        t[col] = pd.to_numeric(t[col].str.replace(",", "."), errors="coerce")
    return t


def charger():
    """Table des communes : taux par type d'infraction + indicateurs INSEE."""
    d = pd.read_csv("donnees/delinquance_communes.csv.gz", sep=";", decimal=",",
                    dtype={"CODGEO_2025": str}).rename(columns={"CODGEO_2025": "code"})
    d = d[d.annee.isin(ANNEES) & d.indicateur.isin(TYPES)]
    # Cellules non diffusées (secret statistique, petits effectifs) : on prend la valeur de
    # remplacement publiée par le ministère (moyenne des communes non diffusées du département).
    d["faits"] = d.nombre.fillna(d.complement_info_nombre)
    d["diffuse"] = d.est_diffuse == "diff"
    g = d.groupby(["code", "indicateur"]).agg(faits=("faits", "sum"), pop=("insee_pop", "sum"),
                                               diffuse=("diffuse", "mean")).reset_index()
    g["taux"] = 1000 * g.faits / g["pop"]            # pour 1 000 habitants et par an
    taux = g.pivot(index="code", columns="indicateur", values="taux").rename(columns=TYPES)
    diff = g.pivot(index="code", columns="indicateur", values="diffuse").rename(columns=TYPES)

    c = lire("insee_comparateur.csv", ["P22_POP", "SUPERF", "MED21", "TP6021", "P22_CHOM1564",
                                       "P22_ACT1564", "P22_LOG", "P22_RSECOCC"])
    p = lire("rp2022_population.csv", ["P22_POP1529"])
    l = lire("rp2022_logement.csv", ["P22_RP", "P22_RP_LOCHLMV"])
    x = c.merge(p, on="CODGEO").merge(l, on="CODGEO").set_index("CODGEO")
    insee = pd.DataFrame({
        "population": x.P22_POP,
        "densite": x.P22_POP / x.SUPERF,
        "revenu": x.MED21,
        "pauvrete": x.TP6021,
        "chomage": 100 * x.P22_CHOM1564 / x.P22_ACT1564,
        "jeunes": 100 * x.P22_POP1529 / x.P22_POP,
        "hlm": 100 * x.P22_RP_LOCHLMV / x.P22_RP,
        "secondaires": 100 * x.P22_RSECOCC / x.P22_LOG,
    })
    insee["log_densite"] = np.log10(insee.densite.where(insee.densite > 0))
    df = taux.join(insee, how="inner")
    arrondissements = df.index.str.match(r"^(751\d\d|6938\d|132\d\d)$")  # Paris, Lyon, Marseille comptés en villes entières
    df = df[(df.population >= SEUIL) & ~df.index.str.startswith("97") & ~arrondissements]
    return df, diff.loc[df.index]


def residus(y, x):
    """Résidus de la régression linéaire de y sur x (ce que x n'explique pas)."""
    pente, ordonnee = np.polyfit(x, y, 1)
    return y - (pente * x + ordonnee)


def correlations(df):
    """Spearman brute, puis partielle à densité égale, pour chaque type × variable."""
    brute, partielle = {}, {}
    rang = df[list(TYPES.values()) + list(VARIABLES)].rank()
    for t in TYPES.values():
        brute[t], partielle[t] = {}, {}
        for v in VARIABLES:
            ok = df[[t, v, "log_densite"]].notna().all(axis=1)
            brute[t][v] = df.loc[ok, [t, v]].corr("spearman").iloc[0, 1]
            if v != "log_densite":  # corrélation de Spearman partielle : on retire aux rangs la part due à la densité
                r = rang.loc[ok]
                partielle[t][v] = np.corrcoef(residus(r[t], r.log_densite), residus(r[v], r.log_densite))[0, 1]
    return pd.DataFrame(brute).T, pd.DataFrame(partielle).T


def r2(y, X):
    """Part de la variance de y expliquée par une régression linéaire sur les colonnes de X."""
    A = np.column_stack([np.ones(len(X)), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    return 1 - ((y - A @ coef) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def regression(df):
    """R² du log du taux : densité seule, puis les sept variables ensemble."""
    out = {}
    for t in TYPES.values():
        data = pd.concat([np.log(df[t].clip(lower=0.05)), df[list(VARIABLES)]], axis=1).dropna()
        y = data[t].to_numpy()
        out[t] = {"r2_densite": r2(y, data[["log_densite"]]), "r2_tout": r2(y, data[list(VARIABLES)])}
    return pd.DataFrame(out).T


def saisonnalite():
    """Indice saisonnier mensuel (France métropolitaine, 2012-2019, état 4001)."""
    m = pd.read_excel("donnees/etat4001_mensuel.xlsx", sheet_name="France_Métro").set_index("Index")
    m = m.drop(columns="libellé index")
    m.columns = pd.to_datetime(m.columns.str.strip("_"), format="%Y_%m")
    m = m.loc[:, (m.columns.year >= 2012) & (m.columns.year <= 2019)].sort_index(axis=1)
    groupes = {  # numéros d'index de l'état 4001
        "Cambriolages de logement": [27, 28],
        "Vols à la tire": [32],
        "Violences physiques non crapuleuses": [7],
        "Violences sexuelles": [46, 47, 48, 49, 50],
        "Destructions et dégradations": [62, 63, 66, 67, 68],
        "Usage de stupéfiants": [57],
        "Vols liés aux véhicules": [35, 36, 37, 38],
    }
    jours = m.columns.days_in_month
    res = {}
    for nom, idx in groupes.items():
        s = m.loc[idx].sum() / jours                          # faits par jour
        tendance = s.rolling(12, center=True).mean()          # moyenne mobile sur un an
        ratio = (s / tendance).dropna()
        indice = ratio.groupby(ratio.index.month).mean()
        res[nom] = (100 * indice / indice.mean()).round(1).tolist()  # base 100 = mois moyen
    return res


def departements():
    """Taux départementaux moyens 2023-2025, toutes communes (non diffusées comprises)."""
    d = pd.read_csv("donnees/delinquance_communes.csv.gz", sep=";", decimal=",",
                    dtype={"CODGEO_2025": str})
    d = d[d.annee.isin(ANNEES) & d.indicateur.isin(TYPES) & ~d.CODGEO_2025.str.startswith("97")]
    d["faits"] = d.nombre.fillna(d.complement_info_nombre)
    d["dep"] = d.CODGEO_2025.str[:2]
    d = d[~d.CODGEO_2025.str.match(r"^(751\d\d|6938\d|132\d\d)$")]
    faits = d.groupby(["dep", "indicateur"]).faits.sum().unstack().rename(columns=TYPES)
    pop = d.drop_duplicates(["CODGEO_2025", "annee"]).groupby("dep").insee_pop.sum()
    return (1000 * faits.div(pop, axis=0)).round(2)


def figures(df, partielle, brute, saison, dep):
    """Données des graphiques du rapport (pgfplots) et carte statique des départements."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    R = "rapport/donnees/"
    courts = dict(zip(saison, ["cambriolages", "tire", "violences", "sexuelles", "degradations", "stupefiants", "vehicules"]))
    pd.DataFrame(saison, index=pd.Index(range(1, 13), name="mois")).rename(columns=courts).to_csv(R + "saison.dat", sep="\t")
    nuage = df[["pauvrete", "Violences hors famille", "revenu", "Cambriolages", "log_densite"]].dropna()
    nuage.columns = ["pauvrete", "violences", "revenu", "cambriolages", "logdensite"]
    nuage.round(3).to_csv(R + "nuage.dat", sep="\t", index=False)
    for nom, tab in [("partielle", partielle), ("brute", brute.drop(columns="log_densite"))]:
        lignes = [(j, i, round(tab.iloc[i, j], 2)) for i in range(len(tab)) for j in range(tab.shape[1])]
        pd.DataFrame(lignes, columns=["x", "y", "r"]).to_csv(R + f"corr_{nom}.dat", sep="\t", index=False)

    geo = json.load(open("donnees/departements.geojson"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    for ax, t in zip(axes, ["Violences hors famille", "Cambriolages"]):
        polys, valeurs = [], []
        for f in geo["features"]:
            g = f["geometry"]
            parts = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for p in parts:
                polys.append(np.array(p[0]))
                valeurs.append(dep[t].get(f["properties"]["code"], np.nan))
        pc = PolyCollection(polys, array=np.array(valeurs), cmap="YlOrRd", edgecolor="white", linewidth=0.3)
        ax.add_collection(pc)
        ax.autoscale_view(); ax.set_aspect(1.45); ax.axis("off")
        ax.set_title(f"{t}\n(faits pour 1 000 habitants par an)", fontsize=13)
        fig.colorbar(pc, ax=ax, shrink=0.75).ax.tick_params(labelsize=11)
    fig.tight_layout()
    os.makedirs("figures", exist_ok=True)
    fig.savefig("figures/carte_departements.pdf", bbox_inches="tight"); fig.savefig("figures/carte_departements.png", dpi=150, bbox_inches="tight")


def main():
    os.makedirs("tables", exist_ok=True)
    os.makedirs("rapport/donnees", exist_ok=True)
    df, diff = charger()
    brute, partielle = correlations(df)
    beta = regression(df)
    saison = saisonnalite()
    dep = departements()
    figures(df, partielle, brute, saison, dep)
    df.to_csv("tables/communes.csv", float_format="%.3f")
    brute.round(3).to_csv("tables/correlations_brutes.csv")
    partielle.round(3).to_csv("tables/correlations_a_densite_egale.csv")
    beta.round(3).to_csv("tables/regression.csv")
    dep.to_csv("tables/departements.csv")

    res = dict(
        communes=len(df), population=int(df.population.sum()), annees=ANNEES, seuil=SEUIL,
        part_diffusee={t: round(float(diff[t].mean()), 3) for t in TYPES.values()},
        taux_median={t: round(float(df[t].median()), 2) for t in TYPES.values()},
        correlation_brute=brute.round(3).to_dict(), correlation_partielle=partielle.round(3).to_dict(),
        regression=beta.round(3).to_dict(), saisonnalite=saison,
        departements_extremes={t: {"min": [dep[t].idxmin(), float(dep[t].min())], "max": [dep[t].idxmax(), float(dep[t].max())],
                                   "mediane": float(dep[t].median())} for t in TYPES.values()},
        quartiles={v: {t: df.groupby(pd.qcut(df[v], 4, labels=False))[t].median().round(2).tolist()
                       for t in TYPES.values()} for v in ["pauvrete", "revenu", "log_densite", "secondaires"]},
        correlations_entre_variables=df[list(VARIABLES)].corr("spearman").round(2).to_dict(),
    )
    json.dump(res, open("results.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(df)} communes de {SEUIL} habitants et plus")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    print("Spearman brute\n", brute.round(2))
    print("Spearman à densité égale\n", partielle.round(2))
    print("R²\n", beta.round(2))
    print("Saisonnalité\n", pd.DataFrame(saison, index=range(1, 13)).T)
    print(df[list(VARIABLES)].corr("spearman").round(2))


if __name__ == "__main__":
    main()
