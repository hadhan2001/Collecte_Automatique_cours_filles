import json
import math
import random
import re
import sqlite3
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote_plus, urljoin, urlparse, urlunparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options


DOSSIER_DATA = Path("data")
BASE_SQLITE = DOSSIER_DATA / "education_filles_afghanes.db"
CSV_FINAL = DOSSIER_DATA / "education_filles_afghanes.csv"
SCORES_JSON = DOSSIER_DATA / "impact_scores.json"
RESULTATS_BRUTS = DOSSIER_DATA / "resultats_google_bruts.csv"
JOURNAL_FILTRAGE = DOSSIER_DATA / "journal_filtrage.csv"
FICHIER_REQUETES = Path("queries.txt")

# Limites demandées
NOMBRE_PAGES_GOOGLE = 5
PAUSE_MIN = 3
PAUSE_MAX = 6

ENTETES = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/150.0.0.0 Safari/537.36"
    )
}

# Structures ou offres que le programme peut conserver.
MOTS_ORGANISME = (
    "association",
    "collectif",
    "ong",
    "organisation",
    "organisme",
    "fondation",
    "institut",
    "université",
    "universite",
    "école",
    "ecole",
    "académie",
    "academie",
    "centre de formation",
    "plateforme éducative",
    "plateforme educative",
    "programme éducatif",
    "programme educatif",
    "initiative éducative",
    "initiative educative",
)

MOTS_FORMATION = (
    "cours",
    "formation",
    "cours en ligne",
    "formation en ligne",
    "enseignement",
    "éducation",
    "education",
    "apprentissage",
    "classe virtuelle",
    "mentorat",
    "bourse",
    "programme",
    "atelier",
    "tutorat",
    "diplôme",
    "diplome",
    "certificat",
    "université en ligne",
    "universite en ligne",
)

MOTS_PUBLIC_CIBLE = (
    "filles afghanes",
    "fille afghane",
    "femmes afghanes",
    "femme afghane",
    "étudiantes afghanes",
    "etudiantes afghanes",
    "étudiante afghane",
    "etudiante afghane",
    "jeunes filles afghanes",
    "afghan girls",
    "afghan women",
    "women in afghanistan",
    "girls in afghanistan",
)

MOTS_AFGHANISTAN = (
    "afghanistan",
    "afghan",
    "afghane",
    "afghans",
    "afghanes",
)

MOTS_OFFRE = (
    "inscription",
    "s'inscrire",
    "candidature",
    "admission",
    "programme",
    "cours",
    "formation",
    "module",
    "curriculum",
    "niveau",
    "certificat",
    "diplôme",
    "diplome",
    "bourse",
    "mentorat",
    "enseignant",
    "enseignante",
    "étudiant",
    "etudiant",
    "apprenante",
    "en ligne",
    "à distance",
    "a distance",
    "gratuit",
    "gratuite",
)

MOTS_STRUCTURE = (
    "qui sommes-nous",
    "à propos",
    "a propos",
    "notre mission",
    "nos missions",
    "nos programmes",
    "nos cours",
    "nos formations",
    "notre équipe",
    "notre equipe",
    "nos partenaires",
    "contact",
    "inscription",
    "admission",
    "candidature",
    "fondée",
    "fondee",
    "créée",
    "creee",
)

MOTS_ARTICLE = (
    "publié le",
    "publie le",
    "mis à jour le",
    "mis a jour le",
    "temps de lecture",
    "par la rédaction",
    "par la redaction",
    "journaliste",
    "reportage",
    "article",
    "actualité",
    "actualite",
)

MOTS_CAGNOTTE_EVENEMENT = (
    "cagnotte",
    "collecte de fonds",
    "objectif de collecte",
    "faire un don maintenant",
    "pétition",
    "petition",
    "billetterie",
    "réserver une place",
    "reserver une place",
    "événement",
    "evenement",
)

MOTS_OBJECTIFS = (
    "mission",
    "objectif",
    "programme",
    "cours",
    "formation",
    "éducation",
    "education",
    "enseignement",
    "apprentissage",
    "bourse",
    "mentorat",
    "tutorat",
    "compétence",
    "competence",
    "informatique",
    "anglais",
    "langue",
    "université",
    "universite",
    "emploi",
    "autonomie",
    "droits",
    "accès à l'éducation",
    "acces a l'education",
    "partenaire",
    "réseau",
    "reseau",
)

PAGES_UTILES = (
    "qui-sommes-nous",
    "a-propos",
    "about",
    "notre-histoire",
    "missions",
    "programmes",
    "programme",
    "cours",
    "formations",
    "formation",
    "admission",
    "inscription",
    "apply",
    "partners",
    "partenaires",
    "contact",
)

DOMAINES_EXCLUS = (
    # Réseaux sociaux et vidéos
    "facebook.com",
    "instagram.com",
    "linkedin.com",
    "youtube.com",
    "youtu.be",
    "tiktok.com",
    "twitter.com",
    "x.com",

    # Cagnottes, pétitions et événements
    "leetchi.com",
    "gofundme.com",
    "change.org",
    "mesopinions.com",
    "onparticipe.fr",
    "cotizup.com",
    "ulule.com",
    "kisskissbankbank.com",
    "eventbrite.fr",
    "eventbrite.com",
    "billetweb.fr",

    # Encyclopédies
    "wikipedia.org",

    # Sites d'emploi
    "indeed.com",
    "indeed.fr",
    "welcometothejungle.com",
    "glassdoor.fr",
)

CHEMINS_EXCLUS = (
    "/article/",
    "/articles/",
    "/actualite/",
    "/actualites/",
    "/news/",
    "/blog/",
    "/presse/",
    "/reportage/",
    "/podcast/",
    "/video/",
    "/videos/",
    "/cagnotte/",
    "/cagnottes/",
    "/petition/",
    "/petitions/",
    "/evenement/",
    "/evenements/",
    "/event/",
    "/events/",
    "/agenda/",
    "/billetterie/",
    "/emploi/",
    "/emplois/",
    "/stage/",
    "/stages/",
)

DOMAINES_PROFILS = (
    "helloasso.com",
    "annuaire-entreprises.data.gouv.fr",
    "journal-officiel.gouv.fr",
    "pappers.fr",
    "assoce.fr",
)


def nettoyer_texte(texte):
    texte = "" if texte is None else str(texte)
    texte = texte.replace("\xa0", " ")
    texte = texte.replace("\u200e", "")
    texte = texte.replace("\u200f", "")
    texte = re.sub(r"\s+", " ", texte)
    return texte.strip()


def normaliser_url(url):
    url = nettoyer_texte(url)
    if not url:
        return ""

    try:
        parties = urlparse(url)
        if parties.scheme not in ("http", "https"):
            return ""

        domaine = parties.netloc.lower().replace("www.", "")
        chemin = re.sub(r"/+$", "", parties.path or "")
        return urlunparse(("https", domaine, chemin, "", "", ""))
    except Exception:
        return ""


def domaine_de(url):
    return urlparse(url).netloc.lower().replace("www.", "")


def url_est_exclue(url):
    url = normaliser_url(url)
    if not url:
        return True, "URL invalide"

    domaine = domaine_de(url)
    chemin = urlparse(url).path.lower()

    if any(
        domaine == domaine_interdit
        or domaine.endswith("." + domaine_interdit)
        for domaine_interdit in DOMAINES_EXCLUS
    ):
        return True, "Domaine exclu"

    if chemin.endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx")):
        return True, "Document et non page d'organisme ou de cours"

    if any(segment in chemin for segment in CHEMINS_EXCLUS):
        return True, "Chemin correspondant à un article, événement ou cagnotte"

    if domaine.endswith("helloasso.com"):
        chemins_helloasso_exclus = (
            "/collectes/",
            "/evenements/",
            "/adhesions/",
            "/formulaires/",
            "/boutiques/",
            "/paiements/",
        )
        if any(segment in chemin for segment in chemins_helloasso_exclus):
            return True, "Page HelloAsso de collecte ou de paiement"

    return False, ""


def charger_requetes():
    if not FICHIER_REQUETES.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {FICHIER_REQUETES.resolve()}"
        )

    requetes = [
        nettoyer_texte(ligne)
        for ligne in FICHIER_REQUETES.read_text(encoding="utf-8").splitlines()
        if nettoyer_texte(ligne) and not ligne.lstrip().startswith("#")
    ]

    if not requetes:
        raise RuntimeError("Le fichier queries.txt ne contient aucune requête.")

    if len(requetes) != 3:
        raise RuntimeError(
            "Le fichier queries.txt doit contenir exactement 3 requêtes."
        )

    return requetes


def creer_navigateur():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=fr-FR")

    try:
        return webdriver.Chrome(options=options)
    except WebDriverException as erreur:
        raise RuntimeError(
            "Impossible d'ouvrir Google Chrome avec Selenium. "
            "Vérifie que Chrome est installé et que Selenium est à jour."
        ) from erreur


def extraire_resultats_google(driver, requete, page):
    debut = (page - 1) * 10

    # La requête est envoyée telle quelle afin de ne pas réduire
    # artificiellement le nombre de résultats.
    url_google = (
        "https://www.google.com/search?"
        f"q={quote_plus(requete)}&start={debut}&num=10&hl=fr&gl=fr"
    )

    driver.get(url_google)
    time.sleep(random.uniform(PAUSE_MIN, PAUSE_MAX))

    url_courante = driver.current_url.lower()
    contenu = driver.page_source.lower()

    if "sorry/index" in url_courante or "captcha" in contenu:
        print("\nGoogle demande une vérification.")
        input(
            "Résous le CAPTCHA dans Chrome, puis appuie sur Entrée ici..."
        )
        time.sleep(2)

    soup = BeautifulSoup(driver.page_source, "html.parser")
    blocs = soup.select("div.MjjYud") or soup.select("div.g")

    resultats = []
    position_page = 0

    for bloc in blocs:
        titre_tag = bloc.select_one("h3")
        if not titre_tag:
            continue

        lien_tag = titre_tag.find_parent("a")
        if not lien_tag:
            continue

        lien = normaliser_url(lien_tag.get("href", ""))
        if not lien:
            continue

        domaine = domaine_de(lien)
        if "google." in domaine:
            continue

        position_page += 1

        extrait_tag = (
            bloc.select_one("div.VwiC3b")
            or bloc.select_one("div.IsZvec")
            or bloc.select_one("span.aCOpRe")
        )

        resultats.append({
            "requete": requete,
            "page_google": page,
            "position_page": position_page,
            "position_globale": debut + position_page,
            "titre_google": nettoyer_texte(titre_tag.get_text(" ", strip=True)),
            "url": lien,
            "description_google": nettoyer_texte(
                extrait_tag.get_text(" ", strip=True) if extrait_tag else ""
            ),
        })

    return resultats


def collecter_google():
    requetes = charger_requetes()
    navigateur = creer_navigateur()
    tous = []

    try:
        navigateur.get("https://www.google.com/")
        print("\nChrome est ouvert. Accepte les cookies si nécessaire.")
        input("Quand Google est prêt, appuie sur Entrée ici...")

        for numero, requete in enumerate(requetes, start=1):
            print(f"\nRequête {numero}/{len(requetes)} : {requete}")

            for page in range(1, NOMBRE_PAGES_GOOGLE + 1):
                print(f"  Page {page}/{NOMBRE_PAGES_GOOGLE}")
                resultats = extraire_resultats_google(
                    navigateur,
                    requete,
                    page,
                )
                tous.extend(resultats)

                pd.DataFrame(tous).to_csv(
                    RESULTATS_BRUTS,
                    index=False,
                    encoding="utf-8-sig",
                )

    finally:
        navigateur.quit()

    return pd.DataFrame(tous)


def telecharger_page(url):
    try:
        reponse = requests.get(
            url,
            headers=ENTETES,
            timeout=18,
            allow_redirects=True,
        )
        reponse.raise_for_status()

        type_contenu = reponse.headers.get("Content-Type", "")
        if "text/html" not in type_contenu:
            return "", ""

        return reponse.url, reponse.text
    except requests.RequestException:
        return "", ""


def texte_visible(html):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    return nettoyer_texte(soup.get_text(" ", strip=True))


def donnees_structurees_types(html):
    soup = BeautifulSoup(html, "html.parser")
    types = set()

    for script in soup.select('script[type="application/ld+json"]'):
        contenu = script.string or script.get_text()

        try:
            donnees = json.loads(contenu)
        except (json.JSONDecodeError, TypeError):
            continue

        elements = donnees if isinstance(donnees, list) else [donnees]
        index = 0

        while index < len(elements):
            element = elements[index]
            index += 1

            if not isinstance(element, dict):
                continue

            graphe = element.get("@graph", [])
            if isinstance(graphe, list):
                elements.extend(
                    item for item in graphe if isinstance(item, dict)
                )

            valeur = element.get("@type")
            if isinstance(valeur, list):
                types.update(str(x).lower() for x in valeur)
            elif valeur:
                types.add(str(valeur).lower())

    return types


def liens_pages_utiles(url_base, html):
    soup = BeautifulSoup(html, "html.parser")
    domaine = domaine_de(url_base)
    trouves = []

    for lien in soup.select("a[href]"):
        href = urljoin(url_base, lien.get("href", ""))
        texte = nettoyer_texte(lien.get_text(" ", strip=True)).lower()
        chemin = urlparse(href).path.lower()

        if domaine_de(href) != domaine:
            continue

        exclue, _ = url_est_exclue(href)
        if exclue:
            continue

        if any(mot in texte or mot in chemin for mot in PAGES_UTILES):
            normalisee = normaliser_url(href)
            if normalisee and normalisee not in trouves:
                trouves.append(normalisee)

    return trouves[:6]


def compter_occurrences(texte, mots):
    texte = texte.lower()
    return sum(1 for mot in mots if mot in texte)


def page_est_pertinente(titre, extrait, texte, html, url):
    """
    La page est acceptée si elle présente :
    - un organisme ou une offre éducative réelle ;
    - une offre de cours, formation, enseignement ou programme ;
    - un public explicitement afghan, avec priorité aux filles/femmes ;
    - suffisamment d'indices de structure ou d'inscription.
    """
    exclue, raison = url_est_exclue(url)
    if exclue:
        return False, raison

    debut = texte[:15000]
    ensemble = nettoyer_texte(f"{titre} {extrait} {debut}").lower()
    types_schema = donnees_structurees_types(html)

    organisme = compter_occurrences(ensemble, MOTS_ORGANISME)
    formation = compter_occurrences(ensemble, MOTS_FORMATION)
    public_cible = compter_occurrences(ensemble, MOTS_PUBLIC_CIBLE)
    afghanistan = compter_occurrences(ensemble, MOTS_AFGHANISTAN)
    offre = compter_occurrences(ensemble, MOTS_OFFRE)
    structure = compter_occurrences(ensemble, MOTS_STRUCTURE)
    article = compter_occurrences(ensemble, MOTS_ARTICLE)
    collecte = compter_occurrences(ensemble, MOTS_CAGNOTTE_EVENEMENT)

    schema_organisation = bool(
        types_schema.intersection({
            "organization",
            "ngo",
            "nonprofitorganization",
            "educationalorganization",
            "collegeoruniversity",
            "school",
        })
    )

    schema_cours = bool(
        types_schema.intersection({
            "course",
            "educationaloccupationalprogram",
            "learningresource",
        })
    )

    schema_article = bool(
        types_schema.intersection({
            "article",
            "newsarticle",
            "blogposting",
            "reportagenewsarticle",
        })
    )

    schema_evenement = "event" in types_schema

    if afghanistan == 0:
        return False, "Pas de lien clair avec l'Afghanistan ou les Afghans"

    # La mention exacte des filles/femmes afghanes est privilégiée.
    # À défaut, il faut plusieurs indices combinés.
    if public_cible == 0 and not (
        afghanistan >= 2
        and formation >= 2
        and any(
            mot in ensemble
            for mot in (
                "filles",
                "femmes",
                "girls",
                "women",
                "étudiantes",
                "etudiantes",
            )
        )
    ):
        return False, "Public des filles ou femmes afghanes non confirmé"

    if organisme == 0 and formation == 0 and not (
        schema_organisation or schema_cours
    ):
        return False, "Ni organisme ni offre éducative identifiable"

    if formation == 0 and offre == 0 and not schema_cours:
        return False, "Aucun cours, programme ou formation identifiable"

    if schema_article and not (
        schema_organisation or schema_cours
    ):
        return False, "Page structurée comme article de presse"

    if schema_evenement:
        return False, "Page structurée comme événement"

    if article >= 3 and structure < 2 and offre < 2:
        return False, "Contenu principalement journalistique"

    if collecte >= 2 and structure < 2 and offre < 2:
        return False, "Contenu principalement lié à une collecte"

    if structure == 0 and offre < 2 and not (
        schema_organisation or schema_cours
    ):
        return False, "Trop peu d'indices d'un programme ou organisme réel"

    return True, "Organisme, cours ou programme validé"


def extraire_responsable(texte, html):
    motifs = [
        r"(?:fondée|fondé|créée|créé|lancée|lancé)"
        r"\s+(?:en\s+\d{4}\s+)?par\s+([^.;:]{3,140})",
        r"(?:fondateur|fondatrice|cofondateur|cofondatrice)"
        r"\s*[:\-]\s*([^.;:]{3,140})",
        r"(?:directeur|directrice|responsable|président|présidente)"
        r"\s*[:\-]\s*([^.;:]{3,140})",
        r"(?:à l'initiative de|a l'initiative de)"
        r"\s+([^.;:]{3,140})",
    ]

    for motif in motifs:
        resultat = re.search(motif, texte, flags=re.IGNORECASE)
        if resultat:
            return nettoyer_texte(resultat.group(1))

    soup = BeautifulSoup(html, "html.parser")
    auteur = (
        soup.select_one('meta[name="author"]')
        or soup.select_one('meta[property="article:author"]')
    )

    if auteur and auteur.get("content"):
        return nettoyer_texte(auteur.get("content"))

    return "Non trouvé automatiquement"


def extraire_date_creation(texte):
    motifs = [
        r"(?:fondée|fondé|créée|créé|lancée|lancé)"
        r"\s+(?:le\s+)?(\d{1,2}\s+[a-zà-ÿ]+\s+\d{4})",
        r"(?:fondée|fondé|créée|créé|lancée|lancé)"
        r"\s+(?:en\s+)?((?:19|20)\d{2})",
        r"(?:date de création|date de creation|depuis)"
        r"\s*[:\-]?\s*((?:19|20)\d{2})",
    ]

    for motif in motifs:
        resultat = re.search(motif, texte, flags=re.IGNORECASE)
        if resultat:
            return nettoyer_texte(resultat.group(1))

    return "Non trouvée automatiquement"


def extraire_lieu_format(texte, html):
    valeurs = []

    if any(
        expression in texte.lower()
        for expression in (
            "cours en ligne",
            "formation en ligne",
            "100 % en ligne",
            "entièrement en ligne",
            "entierement en ligne",
            "à distance",
            "a distance",
            "classe virtuelle",
            "online course",
            "online learning",
        )
    ):
        valeurs.append("En ligne")

    if any(
        expression in texte.lower()
        for expression in (
            "présentiel",
            "presentiel",
            "sur place",
            "dans nos locaux",
        )
    ):
        valeurs.append("Présentiel")

    if any(
        expression in texte.lower()
        for expression in ("hybride", "hybrid")
    ):
        valeurs.append("Hybride")

    soup = BeautifulSoup(html, "html.parser")
    adresse = soup.select_one("address")

    if adresse:
        valeur = nettoyer_texte(adresse.get_text(" ", strip=True))
        if valeur:
            valeurs.append(valeur[:180])

    motifs = [
        r"(?:siège social|siege social|adresse|lieu)"
        r"\s*[:\-]?\s*([^.;]{5,180})",
        r"(\d{1,4}\s+[^.;]{3,80}\s+"
        r"(?:0[1-9]|[1-8]\d|9[0-5])\d{3}\s+"
        r"[A-ZÀ-ÖØ-Ý][A-Za-zÀ-ÿ\- ]{2,40})",
    ]

    for motif in motifs:
        resultat = re.search(motif, texte, flags=re.IGNORECASE)
        if resultat:
            valeur = nettoyer_texte(resultat.group(1))[:180]
            if valeur not in valeurs:
                valeurs.append(valeur)
            break

    if not valeurs:
        return "Non trouvé automatiquement"

    return " | ".join(valeurs[:3])


def extraire_offre_objectifs(texte):
    phrases = re.split(r"(?<=[.!?])\s+", texte)
    retenues = []
    deja = set()

    priorites = (
        "notre mission",
        "nos programmes",
        "nos cours",
        "nos formations",
        "inscription",
        "admission",
        "candidature",
        "bourse",
        "mentorat",
        "en ligne",
        "à distance",
        "a distance",
    )

    phrases_triees = sorted(
        phrases,
        key=lambda phrase: any(
            mot in phrase.lower() for mot in priorites
        ),
        reverse=True,
    )

    for phrase in phrases_triees:
        phrase_propre = nettoyer_texte(phrase)
        phrase_min = phrase_propre.lower()

        if not (35 <= len(phrase_propre) <= 450):
            continue

        if not any(mot in phrase_min for mot in MOTS_OBJECTIFS):
            continue

        cle = re.sub(r"\W+", "", phrase_min)[:140]
        if cle in deja:
            continue

        retenues.append(phrase_propre)
        deja.add(cle)

        if len(retenues) == 4:
            break

    if retenues:
        return " ".join(retenues)[:1400]

    return "Non trouvés automatiquement"


def nombre_public(texte):
    motif = (
        r"(\d[\d\s.,]*)\s*([kKmM]?)\s*"
        r"(?:vues|abonnés|abonnes|followers|students|learners|étudiants|etudiants)"
    )
    valeurs = []

    for nombre, unite in re.findall(motif, texte, flags=re.IGNORECASE):
        valeur_texte = nombre.replace(" ", "").replace(",", ".")

        try:
            valeur = float(valeur_texte)
        except ValueError:
            continue

        if unite.lower() == "k":
            valeur *= 1_000
        elif unite.lower() == "m":
            valeur *= 1_000_000

        valeurs.append(int(valeur))

    return max(valeurs) if valeurs else 0


def calculer_scores(resultats):
    par_url = defaultdict(list)

    for ligne in resultats.to_dict("records"):
        par_url[ligne["url"]].append(ligne)

    scores = {}

    for url, occurrences in par_url.items():
        meilleure_position = min(
            int(ligne["position_globale"]) for ligne in occurrences
        )

        requetes_distinctes = len({
            ligne["requete"] for ligne in occurrences
        })

        signal_public = max(
            (
                nombre_public(
                    f"{ligne['titre_google']} "
                    f"{ligne['description_google']}"
                )
                for ligne in occurrences
            ),
            default=0,
        )

        # Avec 5 pages, les positions vont normalement de 1 à 50.
        score_position = max(1, 51 - meilleure_position)
        score_position_normalise = score_position / 50 * 70

        bonus_requetes = min(20, (requetes_distinctes - 1) * 10)
        bonus_public = min(
            10,
            round(math.log10(signal_public + 1) * 2, 2)
            if signal_public else 0,
        )

        score = min(
            100,
            round(
                score_position_normalise
                + bonus_requetes
                + bonus_public,
                2,
            ),
        )

        scores[url] = {
            "score_impact": score,
            "meilleure_position_google": meilleure_position,
            "nombre_requetes": requetes_distinctes,
            "vues_abonnes_ou_apprenants_publics": signal_public,
        }

    return scores


def url_canonique(url_finale):
    url_finale = normaliser_url(url_finale)
    domaine = domaine_de(url_finale)

    if any(
        domaine == d or domaine.endswith("." + d)
        for d in DOMAINES_PROFILS
    ):
        return url_finale

    return f"https://{domaine}"


def enrichir(resultats, scores):
    lignes_finales = []
    journal = []
    entites_deja_ajoutees = set()

    urls_ordonnees = sorted(
        scores,
        key=lambda url: scores[url]["score_impact"],
        reverse=True,
    )

    infos_google = {
        url: resultats[resultats["url"] == url].iloc[0].to_dict()
        for url in urls_ordonnees
    }

    for numero, url in enumerate(urls_ordonnees, start=1):
        info = infos_google[url]
        print(f"\nVérification {numero}/{len(urls_ordonnees)} : {url}")

        exclue, raison = url_est_exclue(url)
        if exclue:
            journal.append({
                "url": url,
                "statut": "REJETÉ",
                "raison": raison,
            })
            continue

        url_finale, html = telecharger_page(url)
        if not html:
            journal.append({
                "url": url,
                "statut": "REJETÉ",
                "raison": "Page inaccessible ou non HTML",
            })
            continue

        texte = texte_visible(html)
        valide, raison = page_est_pertinente(
            info["titre_google"],
            info["description_google"],
            texte,
            html,
            url_finale,
        )

        if not valide:
            journal.append({
                "url": url,
                "statut": "REJETÉ",
                "raison": raison,
            })
            continue

        textes = [texte]
        htmls = [html]

        for page_utile in liens_pages_utiles(url_finale, html):
            _, html_utile = telecharger_page(page_utile)

            if html_utile:
                textes.append(texte_visible(html_utile))
                htmls.append(html_utile)
                time.sleep(0.5)

        texte_total = nettoyer_texte(" ".join(textes))
        html_total = "\n".join(htmls)
        url_entite = url_canonique(url_finale)

        if url_entite in entites_deja_ajoutees:
            journal.append({
                "url": url,
                "statut": "DOUBLON",
                "raison": f"Déjà enregistré sous {url_entite}",
            })
            continue

        entites_deja_ajoutees.add(url_entite)

        lignes_finales.append({
            "url_web": url_entite,
            "organisme_ou_responsable": extraire_responsable(
                texte_total,
                html_total,
            ),
            "date_de_creation": extraire_date_creation(texte_total),
            "lieu_ou_format": extraire_lieu_format(
                texte_total,
                html_total,
            ),
            "offre_et_objectifs": extraire_offre_objectifs(texte_total),
            "_score_impact": scores[url]["score_impact"],
            "_score_details": scores[url],
        })

        journal.append({
            "url": url,
            "statut": "ACCEPTÉ",
            "raison": "Organisme, cours ou programme validé",
        })

    pd.DataFrame(journal).to_csv(
        JOURNAL_FILTRAGE,
        index=False,
        encoding="utf-8-sig",
    )

    return lignes_finales


def enregistrer_base(lignes):
    DOSSIER_DATA.mkdir(parents=True, exist_ok=True)

    lignes = sorted(
        lignes,
        key=lambda ligne: ligne["_score_impact"],
        reverse=True,
    )

    colonnes_base = [
        "url_web",
        "organisme_ou_responsable",
        "date_de_creation",
        "lieu_ou_format",
        "offre_et_objectifs",
    ]

    tableau = pd.DataFrame(
        [
            {
                colonne: ligne[colonne]
                for colonne in colonnes_base
            }
            for ligne in lignes
        ],
        columns=colonnes_base,
    )

    tableau.to_csv(
        CSV_FINAL,
        index=False,
        encoding="utf-8-sig",
    )

    connexion = sqlite3.connect(BASE_SQLITE)
    connexion.execute("DROP TABLE IF EXISTS education_filles_afghanes")
    connexion.execute("""
        CREATE TABLE education_filles_afghanes (
            url_web TEXT PRIMARY KEY,
            organisme_ou_responsable TEXT,
            date_de_creation TEXT,
            lieu_ou_format TEXT,
            offre_et_objectifs TEXT
        )
    """)

    tableau.to_sql(
        "education_filles_afghanes",
        connexion,
        if_exists="append",
        index=False,
    )

    connexion.commit()
    connexion.close()

    scores_finaux = {
        ligne["url_web"]: {
            **ligne["_score_details"],
            "score_impact": ligne["_score_impact"],
        }
        for ligne in lignes
    }

    SCORES_JSON.write_text(
        json.dumps(
            scores_finaux,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\nTerminé.")
    print(f"Résultats conservés : {len(tableau)}")
    print(f"Base SQLite : {BASE_SQLITE.resolve()}")
    print(f"CSV : {CSV_FINAL.resolve()}")
    print(f"Journal de filtrage : {JOURNAL_FILTRAGE.resolve()}")


def main():
    DOSSIER_DATA.mkdir(parents=True, exist_ok=True)

    print(
        "Collecte des organismes, cours et programmes "
        "pour les filles afghanes..."
    )

    resultats = collecter_google()

    if resultats.empty:
        raise RuntimeError("Aucun résultat Google n'a été récupéré.")

    scores = calculer_scores(resultats)
    lignes = enrichir(resultats, scores)
    enregistrer_base(lignes)


if __name__ == "__main__":
    main()
