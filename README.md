# Cartographie des crimes et délits en France

**Quelles caractéristiques d'une commune vont de pair avec la délinquance enregistrée, type d'infraction par type d'infraction ?**
Science des données · statistique descriptive · corrélations partielles · saisonnalité · cartographie web · Python, pandas, Leaflet

[![Aperçu de la carte interactive](docs/apercu_carte.png)](https://ashraf-parasha.github.io/crimes-delits/carte_crimes_delits.html)

🗺️ [Ouvrir la carte interactive](https://ashraf-parasha.github.io/crimes-delits/carte_crimes_delits.html) · 📄 [Rapport PDF (7 pages)](rapport/rapport.pdf) · 🇬🇧 [Version anglaise de ce projet](https://github.com/Ashraf-Parasha/crime-mapping-france)

## Problématique

On parle souvent de « la délinquance » comme d'un bloc. **Les cambriolages, les violences, les vols ou les
escroqueries se concentrent-ils dans les mêmes communes, et avec quelles caractéristiques sociales vont-ils
de pair ? À quel moment de l'année sont-ils enregistrés ?**

## Réponse en une ligne

Pas de bloc : à densité égale, les **violences** vont nettement de pair avec la pauvreté (corrélation +0,73,
taux ×3 entre le quart des communes le moins pauvre et le plus pauvre), alors que les **cambriolages et les
escroqueries** suivent plutôt le revenu (+0,29 et +0,31). Les cambriolages culminent en décembre, les violences en juin.

## Données et sources

2 146 communes de métropole de 5 000 habitants et plus, moyenne 2023-2025. Chaque fichier officiel a été pris
sur un miroir public qui le republie.

- **Délinquance enregistrée par commune, 2016-2025** : base communale du SSMSI (ministère de l'Intérieur,
  licence ouverte), via [uolaV/delinquance-france](https://github.com/uolaV/delinquance-france).
- **Série mensuelle départementale, 1996 - août 2022** : « état 4001 » du SSMSI, via
  [MyMsprEPSI/presidential-prediction](https://github.com/MyMsprEPSI/presidential-prediction).
- **Recensement 2022 de l'INSEE** (âge, logement) : cache public du projet
  [hexagonal](https://github.com/lafranceinsoumise/hexagonal), empreintes md5 vérifiées.
- **Comparateur de territoires de l'INSEE, édition 2025** (superficie, chômage, revenu médian, pauvreté) :
  via [IanChel/MSPR-elections](https://github.com/IanChel/MSPR-elections).
- **Contours** : [gregoiredavid/france-geojson](https://github.com/gregoiredavid/france-geojson) ;
  Leaflet 1.9.4 (BSD-2), fond © Esri, © OpenStreetMap, police Inter (SIL OFL 1.1).

## Méthode

1. **Table des communes** : taux pour 1 000 habitants par type d'infraction, joints aux indicateurs INSEE.
2. **Corrélations brutes puis à densité égale** (corrélations partielles), car la densité urbaine explique une
   grande partie des taux bruts ; régression multiple pour démêler pauvreté et revenu.
3. **Saisonnalité** : indice mensuel moyen sur 2012-2019 à partir de la série départementale.
4. **Carte interactive autonome** : huit types d'infraction, taux brut ou écart à ce que la densité laisse
   attendre, calque départemental, classement des villes, fiche commune au clic.

## Résultats

| Type d'infraction | Corrélation avec la pauvreté, à densité égale | Taux médian, quart le moins pauvre → le plus pauvre (‰) |
|---|---|---|
| Violences hors cadre familial | **+0,73** | 1,5 → 4,6 (×3) |
| Violences intrafamiliales | +0,69 | 2,6 → 5,0 |
| Dégradations | +0,67 | 5,7 → 11,0 |
| Usage de stupéfiants | +0,53 | 1,3 → 5,7 |
| Vols sans violence | +0,36 (+0,45 avec les résidences secondaires) | 4,2 → 7,9 |
| Cambriolages | −0,21 (+0,29 avec le revenu) | 3,3 → 2,7 |
| Escroqueries | −0,19 (+0,31 avec le revenu) | 6,2 → 5,8 |

Saisonnalité (2012-2019) : cambriolages au plus haut en décembre (indice 128, contre 88 en mai), violences
en juin (109), vols à la tire en juillet (112), usage de stupéfiants au plus bas en août (88).

![Taux par département](figures/carte_departements.png)

## Limites

- Ce sont des **corrélations, pas des causes**, entre communes et non entre individus.
- Faits **enregistrés**, pas délinquance réelle : ils dépendent des plaintes et de l'activité des forces de
  l'ordre (l'usage de stupéfiants compte des personnes interpellées).
- Taux rapportés à la population résidente : communes touristiques et villes-centres surestimées.
- Indicateurs INSEE très corrélés entre eux (pauvreté et chômage : 0,90).
- Petits effectifs masqués par le secret statistique ; communes de moins de 5 000 habitants et outre-mer exclus.

## Reproduire

```bash
pip install -r requirements.txt
python telecharger.py   # données brutes -> donnees/ (environ 300 Mo, non versionnées)
python crimes.py        # table des communes, corrélations, saisonnalité -> results.json, tables/, figures/, rapport/donnees/
python carte.py         # carte -> carte_crimes_delits.html
cd rapport && pdflatex rapport.tex && pdflatex rapport.tex
```

La carte s'ouvre aussi en local : télécharger `carte_crimes_delits.html` et l'ouvrir dans un navigateur.

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `telecharger.py` | Téléchargement des fichiers officiels depuis leurs miroirs |
| `crimes.py` | Table des communes, corrélations brutes et partielles, régression, saisonnalité |
| `carte.py`, `carte_modele.html` | Génération de la carte interactive |
| `carte_crimes_delits.html` | La carte, autonome (un seul fichier) |
| `tables/` | Résultats : table des communes, corrélations, régression, départements |
| `charte/`, `vendor/` | Charte graphique commune et Leaflet |
| `rapport/` | Rapport de 7 pages et sa source LaTeX |

---

Bilal Ashraf · Master en Ingénierie Mathématique, Université Côte d'Azur
