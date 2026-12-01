import pandas as pd
import streamlit as st

from finbot import graphiques as g
from finbot.analysis import portefeuille as pf
from finbot.data.marche import cours_demo, cours_historiques
from finbot.rapport import rapport_markdown
from finbot.ui import AVERTISSEMENT, afficher_constats

st.title("📈 Analyse de portefeuille")

source = st.radio("Source des cours", ["Démo (actifs fictifs, hors ligne)", "Yahoo Finance", "Fichier CSV de cours"],
                  horizontal=True)

DEFAUT_DEMO = pd.DataFrame({"Actif": ["Tech A", "Tech B", "Banque C", "Énergie D", "Conso E", "Obligations F"],
                            "Poids (%)": [40, 25, 10, 10, 10, 5]})
DEFAUT_YAHOO = pd.DataFrame({"Actif": ["MC.PA", "TTE.PA", "AIR.PA", "SAN.PA", "BNP.PA"],
                             "Poids (%)": [30, 20, 20, 15, 15]})

with st.sidebar:
    st.header("Paramètres")
    taux_sr = st.number_input("Taux sans risque annuel (%)", 0.0, 10.0, 2.0, 0.25) / 100
    poids_max = st.slider("Poids maximal par actif dans l'optimisation (%)", 10, 100, 40, 5) / 100
    periode = st.selectbox("Historique (Yahoo)", ["1y", "2y", "3y", "5y"], index=2)
    indice = st.text_input("Indice de référence (Yahoo)", "^STOXX50E")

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

st.caption(f"Période analysée : {r.index[0]:%d/%m/%Y} au {r.index[-1]:%d/%m/%Y} ({len(r)} séances).")

c = st.columns(6)
c[0].metric("Rendement annualisé", f"{ind.rendement_annuel:.1%}")
c[1].metric("Volatilité", f"{ind.volatilite:.1%}")
c[2].metric("Ratio de Sharpe", f"{ind.sharpe:.2f}", f"{ind_opt.sharpe - ind.sharpe:+.2f} si optimisé")
c[3].metric("Perte max. (drawdown)", f"{ind.max_drawdown:.1%}")
c[4].metric("VaR 95 % (1 jour)", f"{ind.var_95:.2%}", help="Perte journalière dépassée seulement 5 % du temps.")
c[5].metric("Bêta", f"{ind.beta:.2f}" if ind.beta is not None else "n.d.",
            help="Sensibilité aux mouvements de l'indice de référence.")

onglets = st.tabs(["🧭 Diagnostic", "📊 Performance et risque", "🧩 Diversification", "🎯 Optimisation", "📄 Rapport"])

with onglets[0]:
    afficher_constats(constats)

with onglets[1]:
    series = {"Portefeuille actuel": r_p, "Portefeuille optimisé": r_opt}
    if r_indice is not None:
        series[f"Indice ({nom_indice})"] = r_indice
    st.plotly_chart(g.performance_cumulee(series), width="stretch")
    st.plotly_chart(g.courbe_drawdown(pf.drawdown(r_p)), width="stretch")
    st.caption(f"CVaR 95 % : en moyenne, les 5 % pires journées font perdre {ind.cvar_95:.2%}. "
               f"Ratio de Sortino : {ind.sortino:.2f}.")

with onglets[2]:
    a, b = st.columns([1, 1])
    a.plotly_chart(g.heatmap_correlation(r.corr()), width="stretch")
    b.plotly_chart(g.poids_vs_risque(poids, pf.contributions_risque(r, poids)), width="stretch")
    st.caption("Un actif dont la part du risque dépasse nettement son poids « pèse » plus qu'il n'y paraît.")

with onglets[3]:
    front = pf.frontiere_efficiente(r, poids_max=poids_max)
    stats = pd.DataFrame({"volatilite": r.std() * pf.JOURS ** 0.5, "rendement": r.mean() * pf.JOURS})
    points = {"Portefeuille actuel": pf.position(r, poids), "Sharpe maximal": pf.position(r, poids_opt),
              "Variance minimale": pf.position(r, poids_minvar)}
    st.plotly_chart(g.frontiere(front, points, stats), width="stretch")
    tableau = pd.DataFrame({"Actuel": poids, "Sharpe maximal": poids_opt, "Variance minimale": poids_minvar})
    st.dataframe(tableau.style.format("{:.1%}"), width="stretch")
    st.warning("L'optimisation de Markowitz est très sensible aux rendements passés, qui prédisent mal le futur. "
               "Utilisez-la comme piste de réflexion, pas comme une allocation à appliquer telle quelle.", icon="⚠️")

with onglets[4]:
    nb = sum(k.niveau == "alerte" for k in constats)
    resume = (f"Rendement annualisé {ind.rendement_annuel:.1%}, volatilité {ind.volatilite:.1%}, "
              f"Sharpe {ind.sharpe:.2f}, perte maximale {ind.max_drawdown:.1%}. {nb} alerte(s).")
    tab = (pd.DataFrame({"Actif": poids.index, "Poids actuel": [f"{x:.1%}" for x in poids],
                         "Poids optimisé": [f"{poids_opt[a]:.1%}" for a in poids.index]}))
    md = rapport_markdown("Analyse de portefeuille", resume, constats, tab)
    st.download_button("⬇️ Télécharger le rapport (Markdown)", md, file_name="analyse_portefeuille.md")
    st.markdown(md)

st.caption(AVERTISSEMENT)
