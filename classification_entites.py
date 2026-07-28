import json
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup


DOMAINES_CAGNOTTE = (
    "leetchi.com",
    "gofundme.com",
    "onparticipe.fr",
    "cotizup.com",
    "ulule.com",
    "kisskissbankbank.com",
    "helloasso.com",
)

DOMAINES_RESEAUX_SOCIAUX = (
    "facebook.com",
    "instagram.com",
    "linkedin.com",
    "youtube.com",
    "youtu.be",
    "tiktok.com",
    "twitter.com",
    "x.com",
    "snapchat.com",
    "pinterest.com",
    "telegram.org",
    "t.me",
)

DOMAINES_MEDIAS = (
    "lefigaro.fr",
    "lemonde.fr",
    "liberation.fr",
    "france24.com",
    "rfi.fr",
    "radiofrance.fr",
    "francetvinfo.fr",
    "bfmtv.com",
    "cnews.fr",
    "mediapart.fr",
    "courrierinternational.com",
    "la-croix.com",
    "humanite.fr",
    "20minutes.fr",
    "leparisien.fr",
    "lesechos.fr",
    "bbc.com",
    "bbc.co.uk",
    "reuters.com",
    "apnews.com",
    "afp.com",
    "dw.com",
    "aljazeera.com",
    "nytimes.com",
    "theguardian.com",
)

DOMAINES_ORGANISATIONS_INTERNATIONALES = (
    "un.org",
    "unesco.org",
    "unicef.org",
    "unhcr.org",
    "unwomen.org",
    "undp.org",
    "who.int",
    "worldbank.org",
    "iom.int",
    "ilo.org",
    "oecd.org",
    "europa.eu",
    "coe.int",
)

DOMAINES_INSTITUTIONS_PUBLIQUES = (
    "gouv.fr",
    "service-public.fr",
    "education.gouv.fr",
    "diplomatie.gouv.fr",
    "interieur.gouv.fr",
    "enseignementsup-recherche.gouv.fr",
    "assemblee-nationale.fr",
    "senat.fr",
)

DOMAINES_PLATEFORMES = (
    "coursera.org",
    "edx.org",
    "futurelearn.com",
    "udemy.com",
    "khanacademy.org",
    "fun-mooc.fr",
    "openclassrooms.com",
    "moodle.org",
)

SCHEMA_TAGS = {
    "collegeoruniversity": "université",
    "university": "université",
    "school": "école",
    "preschool": "école",
    "highschool": "école",
    "middleschool": "école",
    "elementaryschool": "école",
    "foundation": "fondation",
    "ngo": "ONG",
    "governmentorganization": "institution publique",
    "newsmediaorganization": "journal / média",
    "newspaper": "journal / média",
    "broadcastservice": "journal / média",
    "corporation": "entreprise",
    "course": "programme",
    "educationaloccupationalprogram": "programme",
}

REGLES_TAGS = (
    (
        "université",
        (
            r"\buniversit[ée]\b",
            r"\buniversity\b",
            r"\bfacult[ée]\b",
            r"\bhigher education\b",
        ),
    ),
    (
        "école",
        (
            r"\b[ée]cole\b",
            r"\bschool\b",
            r"\blyc[ée]e?\b",
            r"\bcoll[èe]ge\b",
            r"\bacad[ée]mie\b",
            r"\bacademy\b",
        ),
    ),
    (
        "fondation",
        (
            r"\bfondation\b",
            r"\bfoundation\b",
        ),
    ),
    (
        "association",
        (
            r"\bassociation\b",
            r"\bassociatif\b",
            r"\bloi\s+1901\b",
            r"\bnonprofit association\b",
        ),
    ),
    (
        "collectif",
        (
            r"\bcollectif\b",
            r"\bcollective\b",
        ),
    ),
    (
        "ONG",
        (
            r"\bONG\b",
            r"\bNGO\b",
            r"\bnon[- ]governmental organi[sz]ation\b",
            r"\borganisation non gouvernementale\b",
        ),
    ),
    (
        "journal / média",
        (
            r"\bjournal\b",
            r"\bnewspaper\b",
            r"\bm[ée]dia\b",
            r"\bnews\b",
            r"\bpresse\b",
            r"\bradio\b",
            r"\bt[ée]l[ée]vision\b",
        ),
    ),
    (
        "plateforme",
        (
            r"\bplateforme\b",
            r"\bplatform\b",
            r"\bportal\b",
            r"\bportail\b",
            r"\bMOOC\b",
        ),
    ),
    (
        "programme",
        (
            r"\bprogramme\b",
            r"\bprogram\b",
            r"\binitiative\b",
            r"\bproject\b",
            r"\bprojet\b",
        ),
    ),
    (
        "institution publique",
        (
            r"\bminist[èe]re\b",
            r"\bgovernment\b",
            r"\bgouvernement\b",
            r"\bservice public\b",
            r"\bambassade\b",
            r"\bembassy\b",
        ),
    ),
    (
        "entreprise",
        (
            r"\bentreprise\b",
            r"\bcompany\b",
            r"\bcorporation\b",
            r"\bSAS\b",
            r"\bSARL\b",
            r"\bLtd\b",
            r"\bInc\b",
        ),
    ),
    (
        "organisation",
        (
            r"\borganisation\b",
            r"\borganization\b",
            r"\binstitution\b",
            r"\borganisme\b",
        ),
    ),
)


def nettoyer(texte):
    texte = "" if texte is None else str(texte)
    texte = texte.replace("\xa0", " ")
    texte = texte.replace("\u200e", "")
    texte = texte.replace("\u200f", "")
    return re.sub(r"\s+", " ", texte).strip()


def domaine(url):
    return urlparse(str(url)).netloc.lower().replace("www.", "")


def correspond_domaine(domaine_actuel, domaines):
    return any(
        domaine_actuel == valeur
        or domaine_actuel.endswith("." + valeur)
        for valeur in domaines
    )


def nom_depuis_domaine(url):
    partie = domaine(url).split(".")[0]
    partie = re.sub(r"[-_]+", " ", partie)
    return partie.title() or "Organisme"


def nettoyer_nom(nom):
    nom = nettoyer(nom)

    if not nom:
        return ""

    nom = re.sub(
        r"\s*[\-|–—|]\s*"
        r"(accueil|home|site officiel|official website|"
        r"à propos|a propos|about|contact)\s*$",
        "",
        nom,
        flags=re.IGNORECASE,
    ).strip()

    generiques = {
        "accueil",
        "home",
        "bienvenue",
        "welcome",
        "contact",
        "about",
        "à propos",
        "a propos",
        "cours",
        "formation",
        "programme",
        "éducation",
        "education",
        "site officiel",
        "official website",
    }

    if not 2 <= len(nom) <= 180:
        return ""

    if nom.lower().strip(" .:-") in generiques:
        return ""

    return nom


def lire_json_ld(soup):
    objets = []

    for script in soup.select('script[type="application/ld+json"]'):
        contenu = script.string or script.get_text()

        try:
            donnees = json.loads(contenu)
        except (json.JSONDecodeError, TypeError):
            continue

        file_attente = donnees if isinstance(donnees, list) else [donnees]

        while file_attente:
            objet = file_attente.pop(0)

            if isinstance(objet, dict):
                objets.append(objet)

                graphe = objet.get("@graph")
                if isinstance(graphe, list):
                    file_attente.extend(graphe)

                for valeur in objet.values():
                    if isinstance(valeur, (dict, list)):
                        file_attente.append(valeur)

            elif isinstance(objet, list):
                file_attente.extend(objet)

    return objets


def extraire_nom(soup, objets_json, titre_google, url):
    types_identitaires = {
        "educationalorganization",
        "collegeoruniversity",
        "school",
        "organization",
        "ngo",
        "nonprofitorganization",
        "foundation",
        "governmentorganization",
        "newsmediaorganization",
        "newspaper",
        "corporation",
        "course",
        "educationaloccupationalprogram",
        "website",
    }

    for objet in objets_json:
        valeur_type = objet.get("@type", "")
        types = (
            [str(x).lower() for x in valeur_type]
            if isinstance(valeur_type, list)
            else [str(valeur_type).lower()]
        )

        if any(type_objet in types_identitaires for type_objet in types):
            candidat = nettoyer_nom(objet.get("name", ""))
            if candidat:
                return candidat

    for selecteur in (
        'meta[property="og:site_name"]',
        'meta[name="application-name"]',
        'meta[name="apple-mobile-web-app-title"]',
    ):
        balise = soup.select_one(selecteur)

        if balise and balise.get("content"):
            candidat = nettoyer_nom(balise.get("content"))
            if candidat:
                return candidat

    for h1 in soup.select("h1"):
        candidat = nettoyer_nom(h1.get_text(" ", strip=True))
        if candidat:
            return candidat

    if soup.title:
        candidat = nettoyer_nom(soup.title.get_text(" ", strip=True))
        if candidat:
            return candidat

    candidat = nettoyer_nom(titre_google)
    return candidat or nom_depuis_domaine(url)


def types_schema(objets_json):
    types = set()

    for objet in objets_json:
        valeur = objet.get("@type", "")

        if isinstance(valeur, list):
            types.update(str(x).lower() for x in valeur)
        elif valeur:
            types.add(str(valeur).lower())

    return types


def tag_depuis_domaine(url):
    domaine_actuel = domaine(url)
    chemin = urlparse(str(url)).path.lower()

    if correspond_domaine(domaine_actuel, DOMAINES_CAGNOTTE):
        if domaine_actuel.endswith("helloasso.com"):
            if any(
                segment in chemin
                for segment in (
                    "/collectes/",
                    "/formulaires/",
                    "/paiements/",
                    "/boutiques/",
                )
            ):
                return "cagnotte"
        else:
            return "cagnotte"

    if correspond_domaine(domaine_actuel, DOMAINES_RESEAUX_SOCIAUX):
        return "réseau social"

    if correspond_domaine(domaine_actuel, DOMAINES_MEDIAS):
        return "journal / média"

    if correspond_domaine(
        domaine_actuel,
        DOMAINES_ORGANISATIONS_INTERNATIONALES,
    ):
        return "organisation internationale"

    if correspond_domaine(
        domaine_actuel,
        DOMAINES_INSTITUTIONS_PUBLIQUES,
    ):
        return "institution publique"

    if correspond_domaine(domaine_actuel, DOMAINES_PLATEFORMES):
        return "plateforme"

    return ""


def tag_depuis_schema(objets_json):
    types = types_schema(objets_json)

    for type_schema, tag in SCHEMA_TAGS.items():
        if type_schema in types:
            return tag

    return ""


def tag_depuis_texte(texte_identitaire):
    for tag, motifs in REGLES_TAGS:
        if any(
            re.search(motif, texte_identitaire, flags=re.IGNORECASE)
            for motif in motifs
        ):
            return tag

    return ""


def extraire_nom_et_tag(
    html,
    titre_google,
    url,
    texte_visible="",
):
    """
    Retourne un couple : (nom affiché, tag unique).

    La priorité de classification est :
    1. domaine spécialisé ;
    2. données structurées Schema.org ;
    3. nom du site, titre et début de la page ;
    4. non classé.
    """
    soup = BeautifulSoup(html or "", "html.parser")
    objets_json = lire_json_ld(soup)

    nom = extraire_nom(
        soup,
        objets_json,
        titre_google,
        url,
    )

    tag = tag_depuis_domaine(url)

    if not tag:
        tag = tag_depuis_schema(objets_json)

    if not tag:
        metadonnees = []

        for selecteur in (
            'meta[property="og:site_name"]',
            'meta[property="og:title"]',
            'meta[name="description"]',
            'meta[property="og:description"]',
        ):
            balise = soup.select_one(selecteur)
            if balise and balise.get("content"):
                metadonnees.append(balise.get("content"))

        h1 = soup.select_one("h1")
        titre_page = soup.title.get_text(" ", strip=True) if soup.title else ""

        texte_identitaire = nettoyer(
            " ".join(
                [
                    nom,
                    titre_google,
                    titre_page,
                    " ".join(metadonnees),
                    h1.get_text(" ", strip=True) if h1 else "",
                    texte_visible[:4000],
                ]
            )
        )

        tag = tag_depuis_texte(texte_identitaire)

    return nom, tag or "non classé"
