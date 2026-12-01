"""Composants d'interface Streamlit partagés entre les pages."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from . import graphiques as g
from .analysis.diagnostic import Constat, diagnostiquer, scores_par_categorie, synthese
from .analysis.ratios import RATIOS, calculer_ratios, formater, tableau_lisible
from .rapport import rapport_markdown


def afficher_constats(constats: list[Constat]) -> None:
    """Affiche les constats regroupés par niveau, avec leurs axes d'amélioration."""
    if not constats:
        st.info("Aucun signal particulier détecté avec les règles actuelles.")
        return
    for niveau, titre, boite in [("alerte", "Alertes", st.error),
                                 ("vigilance", "Points de vigilance", st.warning),
                                 ("point_fort", "Points forts", st.success)]:
        groupe = [k for k in constats if k.niveau == niveau]
        if not groupe:
            continue
        st.markdown(f"#### {g.ICONES[niveau]} {titre} ({len(groupe)})")
        for k in groupe:
            texte = f"**{k.titre}** · *{k.categorie}*  \n{k.explication}"
            if k.recommandation:
                texte += f"  \n\n➡️ **Axe d'amélioration :** {k.recommandation}"
            boite(texte, icon=g.ICONES[niveau])


def _indicateur(col, ratios: pd.DataFrame, cle: str, devise: str = "M") -> None:
    libelle, _, fmt, plus_haut_mieux = RATIOS[cle]
    serie = ratios.loc[cle].dropna()
    if serie.empty:
        col.metric(libelle.split(" (")[0], "n.d.")
        return
    val = serie.iloc[-1]
    delta = None
    if len(serie) >= 2:
        d = val - serie.iloc[-2]
        delta = f"{d * 100:+.1f} pts" if fmt == "pct" else f"{d:+.2f}" if fmt == "x" else f"{d:+.0f}"
    col.metric(libelle.split(" (")[0], formater(val, fmt, devise), delta,
               delta_color="normal" if plus_haut_mieux else "inverse")


def analyse_entreprise(etats: pd.DataFrame, nom: str, devise: str = "M") -> None:
    """Affiche l'analyse complète d'une entreprise (utilisée par les deux pages « entreprise »)."""
    ratios = calculer_ratios(etats)
    constats = diagnostiquer(etats, ratios)
    scores = scores_par_categorie(constats)
    resume = synthese(constats)
    annees = list(etats.columns)

    st.markdown(f"### {nom} · {annees[0]}-{annees[-1]}")
    st.markdown(f"**Synthèse :** {resume}")

    c = st.columns(5)
    for col, cle in zip(c, ["croissance_ca", "marge_operationnelle", "roe", "levier", "fcf"]):
        _indicateur(col, ratios, cle, devise)
    st.caption(f"Dernière année : {annees[-1]}. La variation est calculée par rapport à l'année précédente. "
               f"Montants en {devise}.")

    onglets = st.tabs(["🧭 Diagnostic", "📊 Graphiques", "🔢 Ratios détaillés", "📄 Rapport"])

    with onglets[0]:
        gauche, droite = st.columns([3, 2])
        with gauche:
            afficher_constats(constats)
        with droite:
            st.plotly_chart(g.radar(scores), width="stretch")
            st.caption("Score indicatif : 50 = neutre, chaque point fort l'augmente, chaque "
                       "vigilance ou alerte le diminue.")

    with onglets[1]:
        l = lambda cle: etats.loc[cle] if cle in etats.index else None  # noqa: E731
        a, b = st.columns(2)
        a.plotly_chart(g.barres({"Chiffre d'affaires": l("chiffre_affaires")}, f"Chiffre d'affaires ({devise})", devise),
                       width="stretch")
        series_res = {"Résultat net": l("resultat_net"), "Free cash-flow": ratios.loc["fcf"]}
        b.plotly_chart(g.barres({k: v for k, v in series_res.items() if v is not None and v.notna().any()},
                                f"Résultat net et free cash-flow ({devise})", devise), width="stretch")
        marges = {RATIOS[k][0]: ratios.loc[k] for k in ["marge_brute", "marge_ebitda", "marge_operationnelle", "marge_nette"]
                  if ratios.loc[k].notna().any()}
        st.plotly_chart(g.lignes(marges, "Évolution des marges", ".0%"), width="stretch")
        a, b = st.columns(2)
        if ratios.loc["levier"].notna().any():
            a.plotly_chart(g.lignes({"Dette nette / EBITDA": ratios.loc["levier"]}, "Levier financier",
                                    seuils={"Vigilance 2,5x": 2.5, "Alerte 3,5x": 3.5}, suffixe="x"),
                           width="stretch")
        bfr = {RATIOS[k][0]: ratios.loc[k] for k in ["dso", "dio", "dpo"] if ratios.loc[k].notna().any()}
        if bfr:
            b.plotly_chart(g.lignes(bfr, "Besoin en fonds de roulement (en jours de CA)", suffixe=" j"),
                           width="stretch")

    tableau = tableau_lisible(ratios, devise)
    with onglets[2]:
        st.dataframe(tableau, hide_index=True, width="stretch")
        with st.expander("États financiers utilisés"):
            st.dataframe(etats, width="stretch")

    with onglets[3]:
        md = rapport_markdown(f"Analyse financière : {nom}", resume, constats, tableau)
        st.download_button("⬇️ Télécharger le rapport (Markdown)", md, file_name=f"analyse_{nom.replace(' ', '_')}.md")
        st.markdown(md)


AVERTISSEMENT = ("Outil pédagogique : les seuils sont des repères généraux qui varient selon les secteurs. "
                 "Ce n'est pas un conseil en investissement.")
