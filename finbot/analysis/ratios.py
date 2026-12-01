"""Calcul des ratios financiers à partir des états au format standard.

Chaque ratio est calculé pour chaque année disponible. Si un poste nécessaire
manque, le ratio vaut NaN au lieu de faire planter l'analyse.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Métadonnées : libellé, catégorie, format d'affichage, et sens (True = plus haut c'est mieux)
RATIOS = {
    "croissance_ca": ("Croissance du CA", "Croissance", "pct", True),
    "marge_brute": ("Marge brute", "Rentabilité", "pct", True),
    "marge_ebitda": ("Marge d'EBITDA", "Rentabilité", "pct", True),
    "marge_operationnelle": ("Marge opérationnelle", "Rentabilité", "pct", True),
    "marge_nette": ("Marge nette", "Rentabilité", "pct", True),
    "roe": ("ROE (rentabilité des capitaux propres)", "Rentabilité", "pct", True),
    "roa": ("ROA (rentabilité de l'actif)", "Rentabilité", "pct", True),
    "dette_nette": ("Dette nette", "Solvabilité", "montant", False),
    "gearing": ("Gearing (dette nette / capitaux propres)", "Solvabilité", "x", False),
    "levier": ("Levier (dette nette / EBITDA)", "Solvabilité", "x", False),
    "couverture_interets": ("Couverture des intérêts (EBIT / intérêts)", "Solvabilité", "x", True),
    "autonomie_financiere": ("Autonomie financière (CP / total actif)", "Solvabilité", "pct", True),
    "liquidite_generale": ("Liquidité générale", "Liquidité", "x", True),
    "liquidite_reduite": ("Liquidité réduite (hors stocks)", "Liquidité", "x", True),
    "dso": ("Délai clients (jours)", "Efficacité", "jours", False),
    "dio": ("Rotation des stocks (jours de CA)", "Efficacité", "jours", False),
    "dpo": ("Délai fournisseurs (jours de CA)", "Efficacité", "jours", True),
    "rotation_actif": ("Rotation de l'actif (CA / actif)", "Efficacité", "x", True),
    "fcf": ("Free cash-flow", "Trésorerie", "montant", True),
    "marge_fcf": ("Marge de free cash-flow", "Trésorerie", "pct", True),
    "conversion_cash": ("Conversion du résultat en cash (FCF / RN)", "Trésorerie", "x", True),
}


def _ligne(df: pd.DataFrame, cle: str) -> pd.Series:
    if cle in df.index:
        return df.loc[cle].astype(float)
    return pd.Series(np.nan, index=df.columns)


def _div(a: pd.Series, b: pd.Series) -> pd.Series:
    return a / b.replace(0, np.nan)


def calculer_ratios(etats: pd.DataFrame) -> pd.DataFrame:
    """Renvoie un DataFrame (ratios en index, années en colonnes)."""
    g = lambda cle: _ligne(etats, cle)  # noqa: E731

    ca = g("chiffre_affaires")
    ebitda = g("ebitda")
    ebit = g("resultat_exploitation")
    rn = g("resultat_net")
    cp = g("capitaux_propres")
    actif = g("total_actif")
    dette_nette = g("dette_financiere") - g("tresorerie").fillna(0)
    fcf = g("flux_operationnels") - g("capex").fillna(0)

    r = {
        "croissance_ca": ca.pct_change(fill_method=None),
        "marge_brute": _div(ca - g("cout_des_ventes"), ca),
        "marge_ebitda": _div(ebitda, ca),
        "marge_operationnelle": _div(ebit, ca),
        "marge_nette": _div(rn, ca),
        "roe": _div(rn, cp),
        "roa": _div(rn, actif),
        "dette_nette": dette_nette,
        "gearing": _div(dette_nette, cp),
        "levier": _div(dette_nette, ebitda),
        "couverture_interets": _div(ebit, g("charges_interets")),
        "autonomie_financiere": _div(cp, actif),
        "liquidite_generale": _div(g("actif_courant"), g("passif_courant")),
        "liquidite_reduite": _div(g("actif_courant") - g("stocks").fillna(0), g("passif_courant")),
        "dso": _div(g("creances_clients"), ca) * 365,
        "dio": _div(g("stocks"), ca) * 365,
        "dpo": _div(g("dettes_fournisseurs"), ca) * 365,
        "rotation_actif": _div(ca, actif),
        "fcf": fcf,
        "marge_fcf": _div(fcf, ca),
        "conversion_cash": _div(fcf, rn.where(rn > 0)),
    }
    return pd.DataFrame(r).T.reindex(list(RATIOS))


def formater(valeur: float, fmt: str, devise: str = "M") -> str:
    if valeur is None or pd.isna(valeur):
        return "n.d."
    if fmt == "pct":
        return f"{valeur * 100:.1f} %"
    if fmt == "x":
        return f"{valeur:.2f}x"
    if fmt == "jours":
        return f"{valeur:.0f} j"
    return f"{valeur:,.0f} {devise}".replace(",", " ")


def tableau_lisible(ratios: pd.DataFrame, devise: str = "M") -> pd.DataFrame:
    """Version formatée pour affichage (libellés + valeurs en texte)."""
    lignes = []
    for cle, (libelle, categorie, fmt, _) in RATIOS.items():
        if cle not in ratios.index or ratios.loc[cle].isna().all():
            continue
        ligne = {"Catégorie": categorie, "Ratio": libelle}
        for annee in ratios.columns:
            ligne[str(annee)] = formater(ratios.loc[cle, annee], fmt, devise)
        lignes.append(ligne)
    return pd.DataFrame(lignes)
