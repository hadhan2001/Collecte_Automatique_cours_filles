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

st.set_page_config(
    page_title="Éducation des filles afghanes",
    page_icon="🎓",
    layout="wide",
)

st.title("Organismes, cours et formations pour les filles afghanes")
st.caption(
    "Dans la colonne « URL web », le nom de l’organisme ou du programme "
    "est cliquable et ouvre directement son site."
)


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
        "<th>Rang</th><th>URL web</th><th>Organisme ou responsable</th>",
        "<th>Date de création</th><th>Lieu ou format</th>",
        "<th>Offre et objectifs</th>",
        "</tr></thead><tbody>",
    ]

    for rang, (_, ligne) in enumerate(df.iterrows(), start=1):
        url = url_valide(ligne.get("url_web", ""))
        nom = echapper(ligne.get("_nom_organisme", "Organisme"))
        lien = nom
        if url:
            lien = (
                f'<a href="{html.escape(url, quote=True)}" target="_blank" '
                f'rel="noopener noreferrer">{nom}</a>'
            )

        lignes.append(
            "<tr>"
            f"<td class='rang'>{rang}</td>"
            f"<td class='url-organisme'>{lien}</td>"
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

scores = {}
if SCORES_JSON.exists():
    scores = json.loads(SCORES_JSON.read_text(encoding="utf-8"))

noms = {}
if NOMS_JSON.exists():
    noms = json.loads(NOMS_JSON.read_text(encoding="utf-8"))

tableau["_score"] = tableau["url_web"].map(
    lambda url: scores.get(url, {}).get("score_impact", 0)
)
tableau["_nom_organisme"] = tableau["url_web"].map(
    lambda url: noms.get(url) or nom_depuis_url(url)
)
tableau = tableau.sort_values("_score", ascending=False).reset_index(drop=True)

recherche = st.text_input(
    "Rechercher",
    placeholder="Nom, cours, plateforme, école, université, responsable...",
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
    tableau = tableau[masque].reset_index(drop=True)

st.write(f"{len(tableau)} résultat(s)")

st.markdown(
    """
    <style>
    .table-wrapper {width:100%;overflow-x:auto;border:1px solid rgba(128,128,128,.28);border-radius:8px}
    .resultats-table {width:100%;min-width:1250px;border-collapse:collapse;font-size:.93rem}
    .resultats-table th,.resultats-table td {padding:10px 12px;border-bottom:1px solid rgba(128,128,128,.22);text-align:left;vertical-align:top}
    .resultats-table th {background:var(--secondary-background-color)}
    .resultats-table tr:hover td {background:rgba(128,128,128,.07)}
    .rang {width:55px;text-align:center!important;font-weight:600}
    .url-organisme {min-width:230px;font-weight:700}
    .url-organisme a {text-decoration:none}
    .url-organisme a:hover {text-decoration:underline}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(tableau_html(tableau), unsafe_allow_html=True)

# Le CSV conserve les cinq colonnes d'origine.
affichage_csv = tableau[[
    "url_web",
    "organisme_ou_responsable",
    "date_de_creation",
    "lieu_ou_format",
    "offre_et_objectifs",
]]

csv = affichage_csv.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")

st.download_button(
    "Télécharger les résultats",
    data=csv,
    file_name="education_filles_afghanes.csv",
    mime="text/csv",
)
