"""Mise en page des analyses : bandeau de chiffres, puis note structurée."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from . import graphiques as g
from . import style
from .analysis.diagnostic import Constat, diagnostiquer, synthese, synthese_redigee
from .analysis.ratios import RATIOS, calculer_ratios, tableau_lisible
from .rapport import rapport_markdown

AVERTISSEMENT = ("Outil pédagogique. Les seuils d'analyse sont des repères généraux qui varient selon les secteurs ; "
                 "ce document ne constitue pas un conseil en investissement.")

# Lignes du tableau « Chiffres clés » : (clé, source, format) ; source = "etats" ou "ratios"
_CHIFFRES_CLES = [
    ("Activité", [("chiffre_affaires", "etats", "montant"), ("croissance_ca", "ratios", "pct")]),
    ("Rentabilité", [("marge_brute", "ratios", "pct"), ("marge_operationnelle", "ratios", "pct"),
                     ("marge_nette", "ratios", "pct"), ("roe", "ratios", "pct")]),
    ("Structure financière", [("dette_nette", "ratios", "montant"), ("levier", "ratios", "x"),
                              ("couverture_interets", "ratios", "x"), ("liquidite_generale", "ratios", "x")]),
    ("Exploitation et trésorerie", [("dso", "ratios", "jours"), ("dio", "ratios", "jours"),
                                    ("fcf", "ratios", "montant")]),
]
_LIBELLES = {"chiffre_affaires": "Chiffre d'affaires", "croissance_ca": "Croissance",
             "marge_operationnelle": "Marge d'exploitation", "roe": "ROE", "levier": "Dette nette / EBITDA",
             "couverture_interets": "Couverture des intérêts", "liquidite_generale": "Liquidité générale",
             "dso": "Délai clients (jours)", "dio": "Stocks (jours de CA)"}


def _format(x: float, fmt: str) -> str:
    if fmt == "pct":
        return style.nombre(x * 100 if pd.notna(x) else x, 1, " %")
    if fmt == "x":
        return style.nombre(x, 2, "x")
    if fmt == "jours":
        return style.nombre(x, 0)
    return style.nombre(x, 0)


def afficher_points(constats: list[Constat]) -> None:
    """Liste simple des points d'attention puis des points d'appui."""
    faibles = [k for k in constats if k.niveau in ("alerte", "vigilance")]
    forts = [k for k in constats if k.niveau == "point_fort"]
    style.section(f"Points d'attention ({len(faibles)})")
    if faibles:
        style.liste_points([(k.niveau, k.titre, k.explication) for k in faibles])
    else:
        style.texte("Aucune fragilité notable n'est détectée par les règles d'analyse.")
    if forts:
        style.section(f"Points d'appui ({len(forts)})")
        style.liste_points([(k.niveau, k.titre, k.explication) for k in forts])


def afficher_plan(constats: list[Constat], contexte: str = "au contexte de l'entreprise et de son secteur") -> None:
    """Onglet « Plan d'action » : les recommandations classées par priorité."""
    urgent = [(k.recommandation, k.titre) for k in constats if k.niveau == "alerte" and k.recommandation]
    ensuite = [(k.recommandation, k.titre) for k in constats if k.niveau == "vigilance" and k.recommandation]
    if not urgent and not ensuite:
        style.texte("Aucune action particulière n'est recommandée par les règles d'analyse.")
        return
    style.texte("Les actions ci-dessous découlent directement des points d'attention, classées par priorité. "
                f"Elles constituent des pistes de réflexion à confronter {contexte}.")
    if urgent:
        style.section(f"Priorité haute ({len(urgent)})")
        style.liste_actions(urgent)
    if ensuite:
        style.section(f"À traiter ensuite ({len(ensuite)})")
        style.liste_actions(ensuite, debut=len(urgent) + 1)


def _bandeau_entreprise(nom: str, etats: pd.DataFrame, ratios: pd.DataFrame, devise: str) -> None:
    annees = list(etats.columns)
    ca = etats.loc["chiffre_affaires"]
    items = [("Chiffre d'affaires", f"{style.nombre(ca.iloc[-1], 0)} {devise}",
              style.nombre(ratios.loc["croissance_ca"].iloc[-1] * 100, 1, " %", signe=True) + " sur un an",
              1 if ratios.loc["croissance_ca"].iloc[-1] >= 0 else -1)]
    for cle in ["marge_operationnelle", "roe", "levier", "fcf"]:
        _, _, fmt, plus_haut_mieux = RATIOS[cle]
        s = ratios.loc[cle].dropna()
        if s.empty:
            items.append((_LIBELLES.get(cle, RATIOS[cle][0]), "n.d.", "", 0))
            continue
        val = _format(s.iloc[-1], fmt) + (f" {devise}" if fmt == "montant" else "")
        var, sens = "", 0
        if len(s) >= 2:
            d = s.iloc[-1] - s.iloc[-2]
            var = (style.nombre(d * 100, 1, " pt", signe=True) if fmt == "pct"
                   else style.nombre(d, 2, "x", signe=True) if fmt == "x"
                   else style.nombre(d, 0, f" {devise}", signe=True))
            sens = 0 if abs(d) < 1e-9 else (1 if (d > 0) == plus_haut_mieux else -1)
        items.append((_LIBELLES.get(cle, RATIOS[cle][0]) if cle != "fcf" else "Free cash-flow", val, var, sens))
    style.bandeau(nom, f"Exercices {annees[0]}–{annees[-1]} · {devise}", items)


def _tableau_chiffres_cles(etats: pd.DataFrame, ratios: pd.DataFrame, devise: str) -> None:
    annees = list(etats.columns)[-5:]
    lignes, groupes = [], {}
    for groupe, postes in _CHIFFRES_CLES:
        groupes[len(lignes)] = groupe
        for cle, src, fmt in postes:
            table = etats if src == "etats" else ratios
            if cle not in table.index or table.loc[cle, annees].isna().all():
                continue
            libelle = _LIBELLES.get(cle, RATIOS.get(cle, (cle,))[0])
            if fmt == "montant":
                libelle += f" ({devise})"
            lignes.append([libelle] + [_format(table.loc[cle, a], fmt) for a in annees])
    df = pd.DataFrame(lignes, columns=[""] + [str(a) for a in annees])
    # Les groupes vides sont retirés naturellement : on ne garde que les intertitres suivis d'une ligne
    style.tableau(df, {i: t for i, t in groupes.items() if i < len(df)})


def _graphiques_entreprise(etats: pd.DataFrame, ratios: pd.DataFrame, devise: str, source: str) -> None:
    l = lambda cle: etats.loc[cle] if cle in etats.index else None  # noqa: E731
    a, b = st.columns(2, gap="large")
    with a:
        style.legende(1, f"Chiffre d'affaires ({devise})")
        st.plotly_chart(g.barres({"Chiffre d'affaires": l("chiffre_affaires")}, "", devise), width="stretch")
    with b:
        style.legende(2, f"Résultat net et free cash-flow ({devise})")
        series = {"Résultat net": l("resultat_net"), "Free cash-flow": ratios.loc["fcf"]}
        st.plotly_chart(g.barres({k: v for k, v in series.items() if v is not None and v.notna().any()}, "", devise),
                        width="stretch")
    style.legende(3, "Évolution des marges")
    marges = {RATIOS[k][0]: ratios.loc[k] for k in ["marge_brute", "marge_ebitda", "marge_operationnelle", "marge_nette"]
              if ratios.loc[k].notna().any()}
    st.plotly_chart(g.lignes(marges, "", ".0%"), width="stretch")
    a, b = st.columns(2, gap="large")
    if ratios.loc["levier"].notna().any():
        with a:
            style.legende(4, "Dette nette / EBITDA")
            st.plotly_chart(g.lignes({"Dette nette / EBITDA": ratios.loc["levier"]}, "",
                                     seuils={"Vigilance 2,5x": 2.5, "Alerte 3,5x": 3.5}, suffixe="x"),
                            width="stretch")
    bfr = {RATIOS[k][0]: ratios.loc[k] for k in ["dso", "dio", "dpo"] if ratios.loc[k].notna().any()}
    if bfr:
        with b:
            style.legende(5, "Besoin en fonds de roulement (en jours de CA)")
            st.plotly_chart(g.lignes(bfr, "", suffixe=" j"), width="stretch")
    if source:
        style.source(f"{source} ; calculs FinBot Analyse.")


def analyse_entreprise(etats: pd.DataFrame, nom: str, devise: str = "M€", source: str = "") -> None:
    """Analyse complète d'une entreprise : bandeau de chiffres, puis trois onglets."""
    ratios = calculer_ratios(etats)
    constats = diagnostiquer(etats, ratios)
    resume = synthese_redigee(etats, ratios, constats, nom, devise)

    _bandeau_entreprise(nom, etats, ratios, devise)
    onglet_analyse, onglet_plan, onglet_annexes = st.tabs(["Analyse", "Plan d'action", "Annexes"])

    with onglet_analyse:
        style.section("Synthèse")
        style.texte(resume)
        style.section("Chiffres clés")
        _tableau_chiffres_cles(etats, ratios, devise)
        if source:
            style.source(source)
        afficher_points(constats)
        style.section("Graphiques")
        _graphiques_entreprise(etats, ratios, devise, source)

    with onglet_plan:
        afficher_plan(constats)

    with onglet_annexes:
        tableau = tableau_lisible(ratios, devise)
        style.section("Ensemble des ratios calculés")
        st.dataframe(tableau, hide_index=True, width="stretch")
        style.section("États financiers utilisés")
        st.dataframe(etats, width="stretch")
        md = rapport_markdown(f"Analyse financière : {nom}", resume + "\n\n" + synthese(constats), constats, tableau)
        st.download_button("Télécharger la note (Markdown)", md, file_name=f"analyse_{nom.replace(' ', '_')}.md",
                           icon=":material/download:")
