import pandas as pd
import streamlit as st

from finbot import graphiques as g
from finbot.analysis import portefeuille as pf
from finbot.data.marche import cours_demo, cours_historiques
from finbot.rapport import rapport_markdown
from finbot import style
from finbot.style import nombre, pied_de_page, titre_page
from finbot.ui import AVERTISSEMENT, afficher_plan, afficher_points

titre_page("Portefeuille", "Performance, risque, diversification et allocation optimisée.")

source = st.radio("Source des cours", ["Démo (actifs fictifs, hors ligne)", "Yahoo Finance", "Fichier CSV de cours"],
                  horizontal=True)

DEFAUT_DEMO = pd.DataFrame({"Actif": ["Tech A", "Tech B", "Banque C", "Énergie D", "Conso E", "Obligations F"],
                            "Poids (%)": [40, 25, 10, 10, 10, 5]})
DEFAUT_YAHOO = pd.DataFrame({"Actif": ["MC.PA", "TTE.PA", "AIR.PA", "SAN.PA", "BNP.PA"],
                             "Poids (%)": [30, 20, 20, 15, 15]})

with st.expander("Paramètres d'analyse"):
    p1, p2, p3, p4 = st.columns(4)
    taux_sr = p1.number_input("Taux sans risque annuel (%)", 0.0, 10.0, 2.0, 0.25) / 100
    poids_max = p2.slider("Poids max. par actif (optimisation, %)", 10, 100, 40, 5) / 100
    periode = p3.selectbox("Historique (Yahoo)", ["1y", "2y", "3y", "5y"], index=2)
    indice = p4.text_input("Indice de référence (Yahoo)", "^STOXX50E")

st.markdown("**Composition du portefeuille** (modifiable, les poids sont renormalisés à 100 %)")
fichier = None
if source.startswith("Fichier"):
    fichier = st.file_uploader("CSV : une colonne Date puis une colonne de cours par actif", type="csv")
defaut = DEFAUT_DEMO if source.startswith("Démo") else DEFAUT_YAHOO
cle = f"compo_{source[:4]}"
compo = st.data_editor(defaut, num_rows="dynamic", width="stretch", key=cle)


@st.cache_data(ttl=3600, show_spinner="Téléchargement des cours…")
def _cours(tickers: tuple, periode: str) -> pd.DataFrame:
    return cours_historiques(list(tickers), periode)


if st.button("Analyser le portefeuille", type="primary"):
    st.session_state["pf_lance"] = True
if not st.session_state.get("pf_lance"):
    st.info("Modifiez la composition si besoin puis cliquez sur **Analyser le portefeuille**.")
    st.stop()

compo = compo.dropna()
compo = compo[compo["Poids (%)"] > 0]
if compo.empty:
    st.error("Ajoutez au moins un actif avec un poids positif.")
    st.stop()
poids = pd.Series(compo["Poids (%)"].values, index=compo["Actif"].astype(str).str.strip(), dtype=float)
poids = poids.groupby(level=0).sum()
poids = poids / poids.sum()

try:
    if source.startswith("Démo"):
        prix = cours_demo()
        nom_indice = "Indice"
    elif source.startswith("Yahoo"):
        liste = list(poids.index) + ([indice] if indice else [])
        prix = _cours(tuple(liste), periode)
        nom_indice = indice if indice in prix.columns else None
    else:
        if fichier is None:
            st.error("Importez d'abord un fichier de cours.")
            st.stop()
        prix = pd.read_csv(fichier, index_col=0, parse_dates=True, sep=None, engine="python").ffill().dropna()
        nom_indice = None
except Exception as e:
    st.error(f"Impossible de récupérer les cours : {e}")
    st.stop()

manquants = [a for a in poids.index if a not in prix.columns]
if manquants:
    st.error(f"Cours introuvables pour : {', '.join(manquants)}")
    st.stop()
if len(poids) < 2:
    st.error("Il faut au moins deux actifs pour analyser la diversification.")
    st.stop()

r_tous = pf.rendements(prix)
r = r_tous[list(poids.index)]
r_indice = r_tous[nom_indice] if nom_indice else None
r_p = pf.rendements_portefeuille(r, poids)
ind = pf.indicateurs(r_p, taux_sr, r_indice)
poids_opt = pf.optimiser(r, "sharpe", taux_sr, poids_max)
poids_minvar = pf.optimiser(r, "variance_min", taux_sr, poids_max)
r_opt = pf.rendements_portefeuille(r, poids_opt)
ind_opt = pf.indicateurs(r_opt, taux_sr, r_indice)
constats = pf.diagnostiquer_portefeuille(r, poids, ind, poids_opt, taux_sr)

pct = lambda x, d=1, signe=False: nombre(x * 100, d, " %", signe)  # noqa: E731
contrib = pf.contributions_risque(r, poids)
source_cours = {"Dém": "cours simulés (actifs fictifs)", "Yah": "Yahoo Finance",
                "Fic": "fichier de cours fourni"}[source[:3]]

style.bandeau(
    "Portefeuille · " + str(len(poids)) + " lignes",
    f"{r.index[0]:%d/%m/%Y} – {r.index[-1]:%d/%m/%Y} · {len(r)} séances",
    [("Rendement annualisé", pct(ind.rendement_annuel), "", 1 if ind.rendement_annuel >= 0 else -1),
     ("Volatilité", pct(ind.volatilite), "annualisée", 0),
     ("Ratio de Sharpe", nombre(ind.sharpe, 2), f"optimisé : {nombre(ind_opt.sharpe, 2)}", 0),
     ("Perte maximale", pct(ind.max_drawdown), "depuis un plus haut", -1 if ind.max_drawdown < -0.2 else 0),
     ("VaR 95 % · 1 jour", pct(ind.var_95, 2), f"CVaR : {pct(ind.cvar_95, 2)}", 0),
     ("Bêta", nombre(ind.beta, 2) if ind.beta is not None else "n.d.",
      f"vs {nom_indice}" if nom_indice else "", 0)])

onglet_analyse, onglet_plan, onglet_annexes = st.tabs(["Analyse", "Plan d'action", "Annexes"])

with onglet_analyse:
    style.section("Synthèse")
    faibles = [k.titre[0].lower() + k.titre[1:] for k in constats if k.niveau in ("alerte", "vigilance")]
    phrases = [f"Sur la période étudiée, le portefeuille affiche un rendement annualisé de {pct(ind.rendement_annuel)} "
               f"pour une volatilité de {pct(ind.volatilite)}, soit un ratio de Sharpe de {nombre(ind.sharpe, 2)}.",
               f"Sa perte maximale depuis un plus haut atteint {pct(abs(ind.max_drawdown))}."]
    if faibles:
        phrases.append("Les principaux points d'attention portent sur : "
                       + (", ".join(faibles[:-1]) + " et " + faibles[-1] if len(faibles) > 1 else faibles[0]) + ".")
    if ind_opt.sharpe - ind.sharpe > 0.15:
        phrases.append(f"Une allocation optimisée sur le même historique aurait porté le Sharpe à {nombre(ind_opt.sharpe, 2)}, "
                       "un résultat à interpréter avec prudence car il est calculé sur le passé.")
    style.texte(" ".join(phrases))

    style.section("Composition")
    stats = pd.DataFrame({"volatilite": r.std() * pf.JOURS ** 0.5, "rendement": r.mean() * pf.JOURS})
    compo_tab = pd.DataFrame({
        "Actif": poids.index,
        "Poids": [pct(x) for x in poids],
        "Part du risque": [pct(contrib[a]) for a in poids.index],
        "Rendement annuel moyen": [pct(stats.loc[a, "rendement"]) for a in poids.index],
        "Volatilité": [pct(stats.loc[a, "volatilite"]) for a in poids.index],
        "Poids optimisé": [pct(poids_opt[a]) for a in poids.index],
        "Variance minimale": [pct(poids_minvar[a]) for a in poids.index],
    })
    style.tableau(compo_tab)
    style.source(f"{source_cours} ; calculs FinBot Analyse. Optimisation long-only, poids plafonné à {pct(poids_max, 0)}.")

    afficher_points(constats)

    style.section("Graphiques")
    series = {"Portefeuille actuel": r_p, "Portefeuille optimisé": r_opt}
    if r_indice is not None:
        series[f"Indice ({nom_indice})"] = r_indice
    style.legende(1, "Performance cumulée, base 100")
    st.plotly_chart(g.performance_cumulee(series), width="stretch")
    style.legende(2, "Baisse depuis le plus haut (drawdown)")
    st.plotly_chart(g.courbe_drawdown(pf.drawdown(r_p)), width="stretch")
    a, b = st.columns(2, gap="large")
    with a:
        style.legende(3, "Corrélations entre actifs")
        st.plotly_chart(g.heatmap_correlation(r.corr()), width="stretch")
    with b:
        style.legende(4, "Poids et contribution au risque")
        st.plotly_chart(g.poids_vs_risque(poids, contrib, poids_opt), width="stretch")
    style.legende(5, "Frontière efficiente de Markowitz")
    front = pf.frontiere_efficiente(r, poids_max=poids_max)
    points = {"Portefeuille actuel": pf.position(r, poids), "Sharpe maximal": pf.position(r, poids_opt),
              "Variance minimale": pf.position(r, poids_minvar)}
    st.plotly_chart(g.frontiere(front, points, stats), width="stretch")
    style.source(f"{source_cours} ; calculs FinBot Analyse. L'optimisation de Markowitz est très sensible aux "
                 "rendements passés : c'est une piste de réflexion, pas une allocation à appliquer telle quelle.")


with onglet_plan:
    afficher_plan(constats, "à l'horizon de placement et à la tolérance au risque de l'investisseur")

with onglet_annexes:
    style.section("Matrice des corrélations")
    st.dataframe(r.corr().round(2), width="stretch")
    style.section("Note complète")
    resume = " ".join(phrases)
    tab = pd.DataFrame({"Actif": poids.index, "Poids actuel": [pct(x) for x in poids],
                        "Poids optimisé": [pct(poids_opt[a]) for a in poids.index]})
    md = rapport_markdown("Analyse de portefeuille", style.fr(resume), constats, tab)
    st.download_button("Télécharger la note (Markdown)", md, file_name="analyse_portefeuille.md",
                       icon=":material/download:")

pied_de_page(AVERTISSEMENT)
