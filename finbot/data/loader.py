"""Chargement d'états financiers depuis un fichier CSV ou Excel.

Format attendu (une ligne par poste, une colonne par année) :

    poste,2021,2022,2023
    chiffre_affaires,1200,1350,1420
    resultat_net,80,95,70
    ...

La colonne `poste` accepte les clés de `schema.POSTES` ou leurs libellés.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from .schema import POSTES, POSTES_OBLIGATOIRES

_LIBELLE_VERS_CLE = {v.lower(): k for k, v in POSTES.items()}


def _normaliser_poste(nom: str) -> str | None:
    nom = str(nom).strip()
    if nom in POSTES:
        return nom
    return _LIBELLE_VERS_CLE.get(nom.lower())


def normaliser_etats(df: pd.DataFrame) -> pd.DataFrame:
    """Convertit un tableau brut (poste en 1re colonne) vers le format standard."""
    df = df.copy()
    df = df.set_index(df.columns[0])
    df.index = [_normaliser_poste(i) for i in df.index]
    df = df[[i is not None for i in df.index]]
    df.columns = [int(float(c)) for c in df.columns]
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.sort_index(axis=1)

    manquants = [p for p in POSTES_OBLIGATOIRES if p not in df.index]
    if manquants:
        raise ValueError(
            "Postes obligatoires manquants : " + ", ".join(POSTES[p] for p in manquants)
        )
    return df


def charger_fichier(source, nom_fichier: str | None = None) -> pd.DataFrame:
    """Charge un CSV ou un Excel (chemin ou fichier téléversé dans Streamlit)."""
    nom = nom_fichier or str(source)
    if nom.lower().endswith((".xlsx", ".xls")):
        brut = pd.read_excel(source)
    else:
        if hasattr(source, "read"):
            contenu = source.read()
            if isinstance(contenu, bytes):
                contenu = contenu.decode("utf-8-sig")
            brut = pd.read_csv(io.StringIO(contenu), sep=None, engine="python")
        else:
            brut = pd.read_csv(source, sep=None, engine="python")
    return normaliser_etats(brut)


DOSSIER_EXEMPLES = Path(__file__).resolve().parents[2] / "donnees_exemple"


def charger_exemple() -> pd.DataFrame:
    """États financiers fictifs de « Exemple Industrie SA » (en M€)."""
    return charger_fichier(DOSSIER_EXEMPLES / "comptes_exemple.csv")
