import streamlit as st

from finbot.ui import AVERTISSEMENT

st.title("📊 FinBot Analyse")
st.markdown(
    "Un assistant d'analyse financière qui **calcule les indicateurs clés, trace les graphiques "
    "et propose des axes d'amélioration** argumentés."
)

a, b, c = st.columns(3)
with a:
    st.markdown("### 🏢 Entreprise cotée")
    st.markdown("Entrez un ticker (ex. `AIR.PA`, `MC.PA`, `AAPL`) : récupération automatique des états "
                "financiers, ratios sur 4-5 ans, diagnostic et recommandations.")
    st.page_link("vues/entreprise_cotee.py", label="Analyser une entreprise", icon="➡️")
with b:
    st.markdown("### 📄 Comptes importés")
    st.markdown("Importez un bilan et un compte de résultat (CSV ou Excel) : idéal pour une PME non cotée "
                "ou un cas d'étude.")
    st.page_link("vues/comptes_importes.py", label="Importer des comptes", icon="➡️")
with c:
    st.markdown("### 📈 Portefeuille")
    st.markdown("Analysez un portefeuille : performance, risque (VaR, drawdown), diversification et "
                "allocation optimisée (Markowitz).")
    st.page_link("vues/portefeuille.py", label="Analyser un portefeuille", icon="➡️")

st.divider()
st.markdown("#### Comment ça marche ?")
st.markdown(
    "1. **Données** : Yahoo Finance (via `yfinance`) ou vos propres fichiers.\n"
    "2. **Calcul** : une vingtaine de ratios (rentabilité, solvabilité, liquidité, BFR, trésorerie) "
    "ou d'indicateurs de risque.\n"
    "3. **Diagnostic** : un moteur de règles explicites compare chaque ratio à des seuils et à sa propre "
    "tendance, puis formule un constat et un axe d'amélioration.\n"
    "4. **Restitution** : graphiques interactifs et rapport téléchargeable."
)
st.caption(AVERTISSEMENT)
