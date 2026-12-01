"""Génération d'un rapport Markdown téléchargeable à partir d'une analyse."""

from __future__ import annotations

from datetime import date

import pandas as pd

from .analysis.diagnostic import Constat
from .graphiques import ICONES


def rapport_markdown(titre: str, synthese: str, constats: list[Constat],
                     tableau: pd.DataFrame | None = None, notes: str = "") -> str:
    lignes = [f"# {titre}", "", f"*Rapport généré le {date.today():%d/%m/%Y} par FinBot Analyse.*", "",
              "## Synthèse", "", synthese, ""]
    for niveau, entete in [("alerte", "Alertes"), ("vigilance", "Points de vigilance"), ("point_fort", "Points forts")]:
        groupe = [k for k in constats if k.niveau == niveau]
        if not groupe:
            continue
        lignes += [f"## {ICONES[niveau]} {entete}", ""]
        for k in groupe:
            lignes.append(f"### {k.titre} ({k.categorie})")
            lignes.append(k.explication)
            if k.recommandation:
                lignes.append(f"\n**Axe d'amélioration :** {k.recommandation}")
            lignes.append("")
    if tableau is not None and not tableau.empty:
        lignes += ["## Ratios détaillés", "", tableau.to_markdown(index=False), ""]
    lignes += ["---", "*Analyse automatique à visée pédagogique. Les seuils utilisés sont des repères "
               "généraux qui varient selon les secteurs ; ce rapport ne constitue pas un conseil en investissement.*"]
    if notes:
        lignes += ["", notes]
    return "\n".join(lignes)
