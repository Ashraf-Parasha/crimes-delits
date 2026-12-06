"""Étape 1 : télécharger les données brutes (une seule fois).

Les sites officiels (data.gouv.fr, insee.fr) ne sont pas joignables depuis l'environnement
de calcul ; chaque fichier officiel est donc pris sur un miroir public qui le republie tel quel,
et son empreinte md5 est vérifiée quand le miroir la publie.
  - Délinquance enregistrée par commune, 2016-2025 (SSMSI, ministère de l'Intérieur,
    base communale data.gouv.fr, géographie 2025) : miroir GitHub uolaV/delinquance-france.
  - Série mensuelle par département, 2000 - août 2022 (état 4001, tableaux-4001-ts.xlsx,
    SSMSI sur data.gouv.fr) : miroir GitHub MyMsprEPSI/presidential-prediction.
  - Recensement 2022 de l'INSEE (population par âge, logement) : cache public du projet
    open source hexagonal (stockage S3), empreinte md5 vérifiée.
  - Population, superficie, chômage 2022, revenu médian et taux de pauvreté 2021 (base
    « comparateur de territoires » de l'INSEE, édition 2025) : miroir GitHub IanChel/MSPR-elections.
  - Contours des communes et des départements : gregoiredavid/france-geojson.
"""
import hashlib
import os
import urllib.request

RAW = "https://raw.githubusercontent.com"
S3 = "https://hexagonal-106475418133-eu-west-3-an.s3.eu-west-3.amazonaws.com/cache/files/md5/"
FICHIERS = {  # nom local : (adresse, md5 attendu ou None)
    "delinquance_communes.csv.gz": (RAW + "/uolaV/delinquance-france/f8ed7b79a57888beb79a3b9524e3284124c8fea8/data/raw/ssmsi_all.csv.gz", None),
    "etat4001_mensuel.xlsx": (RAW + "/MyMsprEPSI/presidential-prediction/HEAD/data/origine/securite/tableaux-4001-ts.xlsx", None),
    "rp2022_population.csv": (S3 + "c7/b10049f9b99ae7f8e4da2896bc0cba", "c7b10049f9b99ae7f8e4da2896bc0cba"),
    "rp2022_logement.csv": (S3 + "f0/280edfdd5ea0e676bbe4202ca53c98", "f0280edfdd5ea0e676bbe4202ca53c98"),
    "insee_comparateur.csv": (RAW + "/IanChel/MSPR-elections/HEAD/Dataset%202016/base_cc_comparateur.csv", None),
    "communes.geojson": (RAW + "/gregoiredavid/france-geojson/master/communes-version-simplifiee.geojson", None),
    "departements.geojson": (RAW + "/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson", None),
}

for nom, (url, md5) in FICHIERS.items():
    chemin = os.path.join("donnees", nom)
    if not os.path.exists(chemin):
        print("téléchargement", nom)
        urllib.request.urlretrieve(url, chemin)
    if md5:
        assert hashlib.md5(open(chemin, "rb").read()).hexdigest() == md5, f"empreinte fausse : {nom}"
    print(f"{nom:32s} {os.path.getsize(chemin) / 1e6:7.1f} Mo")
