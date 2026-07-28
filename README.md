# Éducation filles afghanes

Ce projet affiche le nom du site directement dans la colonne **URL web**.

Le nom est cliquable et un tag indique la nature du lien.

Exemples :

```text
AFRANE [association]
UNESCO [organisation internationale]
Leetchi [cagnotte]
Le Figaro [journal / média]
Facebook [réseau social]
```

## Installation

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Avec une base déjà créée

Lance une seule fois :

```bat
python creer_noms_et_tags.py
```

Le script crée :

```text
data/noms_organismes.json
data/tags_organismes.json
```

La base SQLite n’est pas modifiée.

## Lancer l’interface

```bat
python -m streamlit run app.py
```

Un filtre permet de sélectionner les résultats selon leur type.

## Nouvelle collecte

```bat
python collecte_education.py
```

Le collecteur crée automatiquement les noms et les tags.
