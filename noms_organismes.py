import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_SQLITE = Path("data/education_filles_afghanes.db")
NOMS_JSON = Path("data/noms_organismes.json")
RESULTATS_BRUTS = Path("data/resultats_google_bruts.csv")

ENTETES = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    )
}

TYPES = {
    "educationalorganization", "collegeoruniversity", "school",
    "organization", "ngo", "nonprofitorganization", "foundation",
    "course", "educationaloccupationalprogram", "learningresource", "website",
}


def nettoyer(texte):
    texte = "" if texte is None else str(texte)
    return re.sub(r"\s+", " ", texte.replace("\xa0", " ")).strip()


def domaine(url):
    return urlparse(str(url)).netloc.lower().replace("www.", "")


def nom_domaine(url):
    partie = re.sub(r"[-_]+", " ", domaine(url).split(".")[0])
    return partie.title() or "Organisme"


def telecharger(url):
    try:
        reponse = requests.get(url, headers=ENTETES, timeout=18, allow_redirects=True)
        reponse.raise_for_status()
        if "text/html" not in reponse.headers.get("Content-Type", ""):
            return ""
        return reponse.text
    except requests.RequestException:
        return ""


def extraire_nom(html, titre_google, url):
    soup = BeautifulSoup(html, "html.parser")
    generiques = {
        "accueil", "home", "bienvenue", "welcome", "contact", "about",
        "à propos", "a propos", "cours", "formation", "programme",
        "éducation", "education", "site officiel", "official website",
    }

    def propre(nom):
        nom = nettoyer(nom)
        nom = re.sub(
            r"\s*[\-|–—|]\s*(accueil|home|site officiel|official website|"
            r"à propos|a propos|about|contact)\s*$",
            "",
            nom,
            flags=re.IGNORECASE,
        ).strip()
        if not 2 <= len(nom) <= 180:
            return ""
        if nom.lower().strip(" .:-") in generiques:
            return ""
        return nom

    def parcourir(objet):
        if isinstance(objet, dict):
            valeur_type = objet.get("@type", "")
            types = (
                [str(x).lower() for x in valeur_type]
                if isinstance(valeur_type, list)
                else [str(valeur_type).lower()]
            )
            if any(t in TYPES for t in types):
                nom = propre(objet.get("name", ""))
                if nom:
                    return nom
            for valeur in objet.values():
                nom = parcourir(valeur)
                if nom:
                    return nom
        elif isinstance(objet, list):
            for element in objet:
                nom = parcourir(element)
                if nom:
                    return nom
        return ""

    for script in soup.select('script[type="application/ld+json"]'):
        try:
            donnees = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue
        nom = parcourir(donnees)
        if nom:
            return nom

    for selecteur in (
        'meta[property="og:site_name"]',
        'meta[name="application-name"]',
        'meta[name="apple-mobile-web-app-title"]',
    ):
        balise = soup.select_one(selecteur)
        if balise and balise.get("content"):
            nom = propre(balise.get("content"))
            if nom:
                return nom

    for h1 in soup.select("h1"):
        nom = propre(h1.get_text(" ", strip=True))
        if nom:
            return nom

    if soup.title:
        nom = propre(soup.title.get_text(" ", strip=True))
        if nom:
            return nom

    return propre(titre_google) or nom_domaine(url)


def titres_google():
    if not RESULTATS_BRUTS.exists():
        return {}, {}
    tableau = pd.read_csv(RESULTATS_BRUTS)
    if not {"url", "titre_google"}.issubset(tableau.columns):
        return {}, {}
    tableau = tableau.dropna(subset=["url"]).copy()
    tableau["titre_google"] = tableau["titre_google"].fillna("")
    tableau["domaine"] = tableau["url"].map(domaine)
    par_url = tableau.drop_duplicates("url").set_index("url")["titre_google"].to_dict()
    par_domaine = tableau.drop_duplicates("domaine").set_index("domaine")["titre_google"].to_dict()
    return par_url, par_domaine


def main():
    if not BASE_SQLITE.exists():
        raise FileNotFoundError(f"Base introuvable : {BASE_SQLITE.resolve()}")

    connexion = sqlite3.connect(BASE_SQLITE)
    urls = [
        ligne[0]
        for ligne in connexion.execute(
            "SELECT url_web FROM education_filles_afghanes"
        ).fetchall()
    ]
    connexion.close()

    par_url, par_domaine = titres_google()
    noms = {}
    if NOMS_JSON.exists():
        noms = json.loads(NOMS_JSON.read_text(encoding="utf-8"))

    for numero, url in enumerate(urls, start=1):
        if noms.get(url):
            print(f"{numero}/{len(urls)} déjà renseigné : {noms[url]}")
            continue

        print(f"{numero}/{len(urls)} recherche du nom : {url}")
        titre = par_url.get(url) or par_domaine.get(domaine(url)) or ""
        nom = extraire_nom(telecharger(url), titre, url)
        noms[url] = nom
        print(f"  -> {nom}")

    NOMS_JSON.write_text(
        json.dumps(noms, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nTerminé.")
    print(f"Noms enregistrés : {NOMS_JSON.resolve()}")
    print("La base SQLite n'a pas été modifiée.")


if __name__ == "__main__":
    main()
