# Éducation des filles afghanes

Ce projet recherche des organismes, écoles, universités, plateformes,
formations et cours destinés aux filles ou femmes afghanes.

## Installation

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Lancer la collecte

```bat
python collecte_education.py
```

## Afficher les noms dans la colonne URL web

Pour une base déjà créée, lance une seule fois :

```bat
python creer_noms_organismes.py
```

Ce script crée :

```text
data/noms_organismes.json
```

La base SQLite n’est pas modifiée et conserve ses cinq colonnes.

## Lancer l’interface

```bat
python -m streamlit run app.py
```

Dans la colonne **URL web**, le nom de l’organisme, de l’école, de
l’université, de la plateforme ou du programme remplace « Ouvrir le site ».

Le nom est cliquable et ouvre le site correspondant.
