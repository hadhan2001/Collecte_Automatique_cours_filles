import html
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import streamlit as st


BASE_SQLITE = Path("data/education_filles_afghanes.db")
SCORES_JSON = Path("data/impact_scores.json")
NOMS_JSON = Path("data/noms_organismes.json")
TAGS_JSON = Path("data/tags_organismes.json")

st.set_page_config(
    page_title="Éducation des filles afghanes",
    page_icon="🎓",
    layout="wide",
)

st.title("Organismes, cours et formations pour les filles afghanes")
st.caption(
    "Le nom du site est cliquable et son tag indique la nature principale "
    "du lien."
)


def charger_json(chemin):
    if not chemin.exists():
        return {}

    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def nom_depuis_url(url):
    try:
        domaine = urlparse(str(url)).netloc.lower().removeprefix("www.")
        partie = re.sub(r"[-_]+", " ", domaine.split(".")[0])
        return partie.title() or "Organisme"
    except Exception:
        return "Organisme"


def url_valide(url):
    valeur = str(url or "").strip()

    try:
        parties = urlparse(valeur)

        if parties.scheme in ("http", "https") and parties.netloc:
            return valeur
    except Exception:
        pass

    return ""


def echapper(valeur):
    return "" if pd.isna(valeur) else html.escape(str(valeur))


def tableau_html(df):
    lignes = [
        '<div class="table-wrapper"><table class="resultats-table">',
        "<thead><tr>",
        "<th>Rang</th>",
        "<th>URL web</th>",
        "<th>Organisme ou responsable</th>",
        "<th>Date de création</th>",
        "<th>Lieu ou format</th>",
        "<th>Offre et objectifs</th>",
        "</tr></thead><tbody>",
    ]

    for rang, (_, ligne) in enumerate(df.iterrows(), start=1):
        url = url_valide(ligne.get("url_web", ""))
        nom = echapper(ligne.get("_nom_organisme", "Organisme"))
        tag = echapper(ligne.get("_tag_entite", "non classé"))

        lien = nom

        if url:
            lien = (
                f'<a href="{html.escape(url, quote=True)}" '
                f'target="_blank" rel="noopener noreferrer">{nom}</a>'
            )

        cellule_url = (
            f'<div class="lien-et-tag">{lien}'
            f'<span class="tag-entite">{tag}</span></div>'
        )

        lignes.append(
            "<tr>"
            f"<td class='rang'>{rang}</td>"
            f"<td class='url-organisme'>{cellule_url}</td>"
            f"<td>{echapper(ligne.get('organisme_ou_responsable', ''))}</td>"
            f"<td>{echapper(ligne.get('date_de_creation', ''))}</td>"
            f"<td>{echapper(ligne.get('lieu_ou_format', ''))}</td>"
            f"<td>{echapper(ligne.get('offre_et_objectifs', ''))}</td>"
            "</tr>"
        )

    lignes.append("</tbody></table></div>")
    return "".join(lignes)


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

scores = charger_json(SCORES_JSON)
noms = charger_json(NOMS_JSON)
tags = charger_json(TAGS_JSON)

tableau["_score"] = tableau["url_web"].map(
    lambda url: scores.get(url, {}).get("score_impact", 0)
)

tableau["_nom_organisme"] = tableau["url_web"].map(
    lambda url: noms.get(url) or nom_depuis_url(url)
)

tableau["_tag_entite"] = tableau["url_web"].map(
    lambda url: tags.get(url) or "non classé"
)

tableau = tableau.sort_values(
    "_score",
    ascending=False,
).reset_index(drop=True)

tags_disponibles = sorted(
    tag
    for tag in tableau["_tag_entite"].dropna().unique()
    if str(tag).strip()
)

tag_selectionne = st.sidebar.selectbox(
    "Filtrer par type",
    ["Tous les types"] + tags_disponibles,
)

recherche = st.text_input(
    "Rechercher",
    placeholder=(
        "Nom, association, fondation, université, journal, cagnotte..."
    ),
)

if tag_selectionne != "Tous les types":
    tableau = tableau[
        tableau["_tag_entite"] == tag_selectionne
    ].reset_index(drop=True)

if recherche:
    masque = tableau.astype(str).apply(
        lambda colonne: colonne.str.contains(
            recherche,
            case=False,
            na=False,
            regex=False,
        )
    ).any(axis=1)

    tableau = tableau[masque].reset_index(drop=True)

st.write(f"{len(tableau)} résultat(s)")

st.markdown(
    """
    <style>
    .table-wrapper {
        width: 100%;
        overflow-x: auto;
        border: 1px solid rgba(128,128,128,.28);
        border-radius: 8px;
    }

    .resultats-table {
        width: 100%;
        min-width: 1250px;
        border-collapse: collapse;
        font-size: .93rem;
    }

    .resultats-table th,
    .resultats-table td {
        padding: 10px 12px;
        border-bottom: 1px solid rgba(128,128,128,.22);
        text-align: left;
        vertical-align: top;
    }

    .resultats-table th {
        background: var(--secondary-background-color);
    }

    .resultats-table tr:hover td {
        background: rgba(128,128,128,.07);
    }

    .rang {
        width: 55px;
        text-align: center !important;
        font-weight: 600;
    }

    .url-organisme {
        min-width: 260px;
        font-weight: 700;
    }

    .url-organisme a {
        text-decoration: none;
    }

    .url-organisme a:hover {
        text-decoration: underline;
    }

    .lien-et-tag {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
    }

    .tag-entite {
        display: inline-block;
        padding: 2px 8px;
        border: 1px solid rgba(128,128,128,.38);
        border-radius: 999px;
        background: rgba(128,128,128,.12);
        font-size: .78rem;
        font-weight: 600;
        white-space: nowrap;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    tableau_html(tableau),
    unsafe_allow_html=True,
)

# Le CSV et la base conservent les cinq colonnes d'origine.
affichage_csv = tableau[
    [
        "url_web",
        "organisme_ou_responsable",
        "date_de_creation",
        "lieu_ou_format",
        "offre_et_objectifs",
    ]
]

csv = affichage_csv.to_csv(
    index=False,
    encoding="utf-8-sig",
).encode("utf-8-sig")

st.download_button(
    "Télécharger les résultats",
    data=csv,
    file_name="education_filles_afghanes.csv",
    mime="text/csv",
)
