"""Identité visuelle : un bandeau façon terminal financier, puis une mise en page de note de recherche."""

from __future__ import annotations

import re
from html import escape

import pandas as pd
import streamlit as st

_CSS = """
<style>
.block-container { padding-top: 1.6rem; max-width: 1180px; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"] { display: none; }
h1, h2, h3, h4 { letter-spacing: -0.01em; color: #111418; }
.fb-mono { font-family: "IBM Plex Mono", ui-monospace, monospace; }

/* Titre de page */
.fb-page { margin: 0.2rem 0 1.2rem 0; }
.fb-page-titre { font-size: 1.9rem; font-weight: 600; color: #111418; margin: 0; line-height: 1.2; }
.fb-page-sous { color: #4d5560; margin-top: 0.3rem; font-size: 0.98rem; }

/* Bandeau terminal */
.fb-bandeau { background: #111418; color: #e6e6e3; border-radius: 3px; padding: 0.9rem 1.2rem 1rem 1.2rem;
              margin: 1.2rem 0 1.6rem 0; font-family: "IBM Plex Mono", ui-monospace, monospace; }
.fb-bandeau-tete { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;
                   border-bottom: 1px solid #2d333b; padding-bottom: 0.55rem; margin-bottom: 0.7rem; }
.fb-bandeau-nom { color: #e3b341; font-weight: 600; font-size: 0.95rem; text-transform: uppercase; letter-spacing: 0.03em; }
.fb-bandeau-info { color: #8b949e; font-size: 0.78rem; text-transform: uppercase; }
.fb-bandeau-ligne { display: grid; grid-template-columns: repeat(auto-fit, minmax(125px, 1fr)); gap: 0.6rem 1.4rem; }
.fb-kpi-lib { color: #8b949e; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; }
.fb-kpi-val { color: #f0f0ed; font-size: 1.25rem; font-weight: 500; margin-top: 0.1rem; }
.fb-kpi-var { font-size: 0.78rem; margin-top: 0.05rem; color: #8b949e; }
.fb-hausse { color: #3fb950; } .fb-baisse { color: #f85149; }

/* Sections de la note */
.fb-section { font-family: "IBM Plex Mono", ui-monospace, monospace; font-size: 0.76rem; font-weight: 600;
              text-transform: uppercase; letter-spacing: 0.08em; color: #111418;
              border-top: 2px solid #111418; padding-top: 0.45rem; margin: 2rem 0 0.8rem 0; }
.fb-texte { font-size: 1.02rem; line-height: 1.65; color: #1f2328; max-width: 820px; }

/* Tableaux à filets fins */
.fb-table { width: 100%; border-collapse: collapse; font-size: 0.88rem; margin-bottom: 0.4rem; border: none !important; }
.fb-table th, .fb-table td { border-left: none !important; border-right: none !important; border-top: none !important;
                             background: transparent !important; }
.fb-table th { font-family: "IBM Plex Mono", ui-monospace, monospace; font-weight: 500; font-size: 0.74rem;
               text-transform: uppercase; color: #57606a; text-align: right; padding: 0.35rem 0.6rem;
               border-bottom: 1px solid #111418; }
.fb-table th:first-child, .fb-table td:first-child { text-align: left; padding-left: 0; }
.fb-table td { padding: 0.38rem 0.6rem; border-bottom: 1px solid #e4e4e0; text-align: right; color: #1f2328; }
.fb-table td.num { font-family: "IBM Plex Mono", ui-monospace, monospace; font-variant-numeric: tabular-nums; }
.fb-table tr.fb-groupe td { font-family: "IBM Plex Mono", ui-monospace, monospace; font-size: 0.72rem;
                            text-transform: uppercase; color: #57606a; padding-top: 0.8rem; border-bottom: none; }

/* Points d'attention : liste simple */
.fb-liste { list-style: none; padding: 0; margin: 0; }
.fb-liste li { display: grid; grid-template-columns: 16px 1fr; padding: 0.45rem 0; line-height: 1.55; color: #30363d; }
.fb-pastille { width: 8px; height: 8px; border-radius: 50%; margin-top: 0.55rem; }
.fb-liste b { color: #111418; font-weight: 600; }

/* Plan d'action */
.fb-actions { padding-left: 1.4rem; margin: 0; }
.fb-actions li { padding: 0.45rem 0 0.45rem 0.3rem; line-height: 1.55; color: #1f2328; }
.fb-actions li::marker { font-family: "IBM Plex Mono", ui-monospace, monospace; color: #57606a; }
.fb-origine { display: block; font-size: 0.82rem; color: #6e7781; }

/* Légendes de graphiques */
.fb-graph { font-family: "IBM Plex Mono", ui-monospace, monospace; font-size: 0.76rem; color: #111418;
            margin: 0.8rem 0 0 0; }
.fb-graph b { font-weight: 600; }
.fb-source { font-size: 0.74rem; color: #6e7781; margin: -0.6rem 0 0.8rem 0; font-style: italic; }
.fb-pied { color: #6e7781; font-size: 0.78rem; border-top: 1px solid #d0d0cc; padding-top: 0.7rem; margin-top: 2.5rem; }

/* Accueil */
.fb-module { display: grid; grid-template-columns: 3rem 1fr; padding: 1rem 0; border-bottom: 1px solid #e4e4e0; }
.fb-module-num { font-family: "IBM Plex Mono", ui-monospace, monospace; color: #b08a00; font-size: 0.9rem; padding-top: 0.15rem; }
.fb-module h4 { margin: 0 0 0.25rem 0; font-size: 1.1rem; }
.fb-module p { margin: 0; color: #4d5560; line-height: 1.5; }
</style>
"""

COULEURS_NIVEAU = {"alerte": "#d03b3b", "vigilance": "#ec7a08", "point_fort": "#2e8b57"}


def fr(texte: str) -> str:
    """Passe les décimales d'un texte au format français (3.9 -> 3,9)."""
    return re.sub(r"(\d)\.(\d)", r"\1,\2", texte)


def nombre(x: float, decimales: int = 1, suffixe: str = "", signe: bool = False) -> str:
    if x is None or pd.isna(x):
        return "n.d."
    s = f"{x:+,.{decimales}f}" if signe else f"{x:,.{decimales}f}"
    return s.replace(",", " ").replace(".", ",") + suffixe


def appliquer_style() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def titre_page(titre: str, sous_titre: str = "") -> None:
    html = f'<div class="fb-page"><div class="fb-page-titre">{escape(titre)}</div>'
    if sous_titre:
        html += f'<div class="fb-page-sous">{escape(sous_titre)}</div>'
    st.markdown(html + "</div>", unsafe_allow_html=True)


def bandeau(nom: str, info: str, indicateurs: list[tuple[str, str, str, int]]) -> None:
    """indicateurs : (libellé, valeur, variation, sens) avec sens = 1 favorable, -1 défavorable, 0 neutre."""
    cases = []
    for lib, val, var, sens in indicateurs:
        classe = {1: "fb-hausse", -1: "fb-baisse"}.get(sens, "")
        cases.append(f'<div><div class="fb-kpi-lib">{escape(lib)}</div><div class="fb-kpi-val">{escape(val)}</div>'
                     f'<div class="fb-kpi-var {classe}">{escape(var)}</div></div>')
    st.markdown(f'<div class="fb-bandeau"><div class="fb-bandeau-tete"><span class="fb-bandeau-nom">{escape(nom)}</span>'
                f'<span class="fb-bandeau-info">{escape(info)}</span></div>'
                f'<div class="fb-bandeau-ligne">{"".join(cases)}</div></div>', unsafe_allow_html=True)


def section(titre: str) -> None:
    st.markdown(f'<div class="fb-section">{escape(titre)}</div>', unsafe_allow_html=True)


def texte(contenu: str) -> None:
    st.markdown(f'<div class="fb-texte">{escape(fr(contenu))}</div>', unsafe_allow_html=True)


def tableau(df: pd.DataFrame, groupes: dict[int, str] | None = None) -> None:
    """Tableau HTML sobre. La 1re colonne est un libellé, les autres des nombres déjà formatés.
    `groupes` : {index de ligne: intitulé} pour insérer des intertitres."""
    entetes = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    lignes = []
    for i, (_, ligne) in enumerate(df.iterrows()):
        if groupes and i in groupes:
            lignes.append(f'<tr class="fb-groupe"><td colspan="{len(df.columns)}">{escape(groupes[i])}</td></tr>')
        cellules = [f"<td>{escape(str(ligne.iloc[0]))}</td>"]
        cellules += [f'<td class="num">{escape(str(v))}</td>' for v in ligne.iloc[1:]]
        lignes.append("<tr>" + "".join(cellules) + "</tr>")
    st.markdown(f'<table class="fb-table"><thead><tr>{entetes}</tr></thead><tbody>{"".join(lignes)}</tbody></table>',
                unsafe_allow_html=True)


def liste_points(points: list[tuple[str, str, str]]) -> None:
    """points : (niveau, titre, explication)."""
    items = "".join(f'<li><span class="fb-pastille" style="background:{COULEURS_NIVEAU[n]}"></span>'
                    f'<span><b>{escape(t)}</b> : {escape(fr(e))}</span></li>' for n, t, e in points)
    st.markdown(f'<ul class="fb-liste">{items}</ul>', unsafe_allow_html=True)


def liste_actions(actions: list[tuple[str, str]], debut: int = 1) -> None:
    """actions : (action, constat d'origine)."""
    items = "".join(f'<li>{escape(fr(a))}<span class="fb-origine">En réponse à : {escape(o.lower())}</span></li>'
                    for a, o in actions)
    st.markdown(f'<ol class="fb-actions" start="{debut}">{items}</ol>', unsafe_allow_html=True)


def legende(numero: int, titre: str) -> None:
    st.markdown(f'<div class="fb-graph"><b>Graphique {numero}</b> · {escape(titre)}</div>', unsafe_allow_html=True)


def source(texte_source: str) -> None:
    st.markdown(f'<div class="fb-source">Source : {escape(texte_source)}</div>', unsafe_allow_html=True)


def module_accueil(numero: str, titre: str, description: str) -> None:
    st.markdown(f'<div class="fb-module"><div class="fb-module-num">{escape(numero)}</div>'
                f'<div><h4>{escape(titre)}</h4><p>{escape(description)}</p></div></div>', unsafe_allow_html=True)


def pied_de_page(contenu: str) -> None:
    st.markdown(f'<div class="fb-pied">{escape(contenu)}</div>', unsafe_allow_html=True)
