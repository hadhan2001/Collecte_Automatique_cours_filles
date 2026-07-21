# Organismes et cours pour les filles afghanes

Ce projet recherche des organismes, écoles, plateformes, programmes,
formations et cours destinés aux filles ou femmes afghanes.

## Périmètre exact

Le programme exécute exactement trois requêtes :

```text
organismes et cours pour filles afghanes
formations et cours en ligne pour filles afghanes
éducation pour filles afghanes
```

Pour chaque requête, il parcourt uniquement les cinq premières pages Google.

Le programme n'ajoute pas de mots négatifs directement dans les requêtes,
afin de ne pas réduire inutilement le nombre de résultats. Les exclusions
sont appliquées après récupération et analyse des pages.

## Résultats conservés

La base contient exactement cinq colonnes :

```text
url_web
organisme_ou_responsable
date_de_creation
lieu_ou_format
offre_et_objectifs
```

`lieu_ou_format` peut contenir par exemple :

```text
En ligne
Présentiel
Hybride
En ligne | Paris
```

## Résultats exclus

Le programme rejette notamment :

- articles de presse ;
- cagnottes ;
- pétitions ;
- événements et billetteries ;
- réseaux sociaux et vidéos ;
- pages sans cours, formation ou programme réel ;
- pages sans lien clair avec les filles ou femmes afghanes.

## Classement

Le classement est calculé dans :

```text
data/impact_scores.json
```

Il tient compte de :

- la meilleure position Google ;
- la présence dans plusieurs des trois requêtes ;
- les nombres publics de vues, abonnés ou apprenants lorsqu'ils sont visibles.

Le score sert uniquement à ordonner les résultats dans Streamlit.

## Installation

Dans CMD :

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Lancer la collecte

```bat
python collecte_education.py
```

Chrome s'ouvre. Accepte les cookies si nécessaire. En cas de CAPTCHA,
résous-le dans Chrome puis confirme dans CMD.

## Lancer l'interface

```bat
python -m streamlit run app.py
```

## Fichiers générés

```text
data/education_filles_afghanes.db
data/education_filles_afghanes.csv
data/impact_scores.json
data/resultats_google_bruts.csv
data/journal_filtrage.csv
```

Le fichier `journal_filtrage.csv` indique pourquoi chaque URL a été acceptée,
rejetée ou considérée comme doublon.
