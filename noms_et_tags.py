import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from classification_entites import extraire_nom_et_tag


BASE_SQLITE = Path("data/education_filles_afghanes.db")
NOMS_JSON = Path("data/noms_organismes.json")
TAGS_JSON = Path("data/tags_organismes.json")
RESULTATS_BRUTS = Path("data/resultats_google_bruts.csv")

ENTETES = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    )
}


def domaine(url):
    return urlparse(str(url)).netloc.lower().replace("www.", "")


def telecharger(url):
    try:
        reponse = requests.get(
            url,
            headers=ENTETES,
            timeout=18,
            allow_redirects=True,
        )
        reponse.raise_for_status()

        if "text/html" not in reponse.headers.get("Content-Type", ""):
            return "", ""

        return reponse.url, reponse.text

    except requests.RequestException:
        return "", ""


def texte_visible(html):
    soup = BeautifulSoup(html or "", "html.parser")

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    return re.sub(
        r"\s+",
        " ",
        soup.get_text(" ", strip=True),
    ).strip()


def titres_google():
    if not RESULTATS_BRUTS.exists():
        return {}, {}

    tableau = pd.read_csv(RESULTATS_BRUTS)

    if not {"url", "titre_google"}.issubset(tableau.columns):
        return {}, {}

    tableau = tableau.dropna(subset=["url"]).copy()
    tableau["titre_google"] = tableau["titre_google"].fillna("")
    tableau["domaine"] = tableau["url"].map(domaine)

    par_url = (
        tableau.drop_duplicates("url")
        .set_index("url")["titre_google"]
        .to_dict()
    )

    par_domaine = (
        tableau.drop_duplicates("domaine")
        .set_index("domaine")["titre_google"]
        .to_dict()
    )

    return par_url, par_domaine


def charger_json(chemin):
    if not chemin.exists():
        return {}

    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def main():
    if not BASE_SQLITE.exists():
        raise FileNotFoundError(
            f"Base introuvable : {BASE_SQLITE.resolve()}"
        )

    connexion = sqlite3.connect(BASE_SQLITE)

    urls = [
        ligne[0]
        for ligne in connexion.execute(
            "SELECT url_web FROM education_filles_afghanes"
        ).fetchall()
    ]

    connexion.close()

    par_url, par_domaine = titres_google()
    noms = charger_json(NOMS_JSON)
    tags = charger_json(TAGS_JSON)

    for numero, url in enumerate(urls, start=1):
        print(f"{numero}/{len(urls)} analyse : {url}")

        url_finale, html = telecharger(url)

        titre = (
            par_url.get(url)
            or par_domaine.get(domaine(url))
            or ""
        )

        nom, tag = extraire_nom_et_tag(
            html,
            titre,
            url_finale or url,
            texte_visible(html),
        )

        noms[url] = nom
        tags[url] = tag

        print(f"  -> {nom} [{tag}]")

    NOMS_JSON.write_text(
        json.dumps(
            noms,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    TAGS_JSON.write_text(
        json.dumps(
            tags,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\nTerminé.")
    print(f"Noms : {NOMS_JSON.resolve()}")
    print(f"Tags : {TAGS_JSON.resolve()}")
    print("La base SQLite n'a pas été modifiée.")


if __name__ == "__main__":
    main()
