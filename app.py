import json
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


BASE_SQLITE = Path("data/education_filles_afghanes.db")
SCORES_JSON = Path("data/impact_scores.json")

st.set_page_config(
    page_title="Éducation des filles afghanes",
    page_icon="🎓",
    layout="wide",
)

st.title("Organismes, cours et formations pour les filles afghanes")
st.caption(
    "Résultats issus de trois requêtes Google et des cinq premières pages. "
    "Les articles, cagnottes, pétitions, événements et réseaux sociaux "
    "sont exclus après analyse."
)

if not BASE_SQLITE.exists():
    st.error(
        "La base n’existe pas encore. Lance d’abord : "
        "`python collecte_education.py`"
    )
    st.stop()

connexion = sqlite3.connect(BASE_SQLITE)

tableau = pd.read_sql_query(
    "SELECT * FROM education_filles_afghanes",
    connexion,
)

connexion.close()

scores = {}

if SCORES_JSON.exists():
    scores = json.loads(
        SCORES_JSON.read_text(encoding="utf-8")
    )

tableau["_score"] = tableau["url_web"].map(
    lambda url: scores.get(url, {}).get("score_impact", 0)
)

tableau = tableau.sort_values(
    "_score",
    ascending=False,
).reset_index(drop=True)

tableau.index = tableau.index + 1

recherche = st.text_input(
    "Rechercher",
    placeholder=(
        "Cours en ligne, informatique, anglais, bourse, "
        "organisme, responsable..."
    ),
)

if recherche:
    masque = tableau.astype(str).apply(
        lambda colonne: colonne.str.contains(
            recherche,
            case=False,
            na=False,
            regex=False,
        )
    ).any(axis=1)

    tableau = tableau[masque]

st.write(f"{len(tableau)} résultat(s)")

affichage = tableau.drop(columns=["_score"])

st.dataframe(
    affichage,
    use_container_width=True,
    hide_index=False,
    column_config={
        "url_web": st.column_config.LinkColumn(
            "URL web",
            display_text="Ouvrir le site",
        ),
        "organisme_ou_responsable": "Organisme ou responsable",
        "date_de_creation": "Date de création",
        "lieu_ou_format": "Lieu ou format",
        "offre_et_objectifs": "Offre et objectifs",
    },
)

csv = affichage.to_csv(
    index=False,
    encoding="utf-8-sig",
).encode("utf-8-sig")

st.download_button(
    "Télécharger les résultats",
    data=csv,
    file_name="education_filles_afghanes.csv",
    mime="text/csv",
)
