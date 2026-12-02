import streamlit as st

from finbot.style import module_accueil, pied_de_page, texte, titre_page
from finbot.ui import AVERTISSEMENT

titre_page("FinBot Analyse", "Analyse financière automatisée d'entreprises et de portefeuilles.")

texte("FinBot Analyse calcule les principaux indicateurs financiers d'une société ou d'un portefeuille, "
      "les compare à des repères usuels et à leur propre tendance, puis rédige une note de synthèse : "
      "chiffres clés, points d'attention argumentés, pistes d'amélioration et graphiques.")

st.write("")
module_accueil("01", "Entreprise cotée",
               "À partir du code Yahoo Finance (AIR.PA, MC.PA, AAPL) : états financiers sur quatre à cinq ans, "
               "une vingtaine de ratios et un diagnostic.")
st.page_link("vues/entreprise_cotee.py", label="Ouvrir le module", icon=":material/arrow_forward:")
module_accueil("02", "Comptes importés",
               "À partir d'un bilan et d'un compte de résultat au format CSV ou Excel. Adapté aux sociétés non "
               "cotées et aux cas d'étude.")
st.page_link("vues/comptes_importes.py", label="Ouvrir le module", icon=":material/arrow_forward:")
module_accueil("03", "Portefeuille",
               "Performance, risque (volatilité, VaR, perte maximale), diversification et allocation optimisée "
               "selon le modèle de Markowitz.")
st.page_link("vues/portefeuille.py", label="Ouvrir le module", icon=":material/arrow_forward:")

pied_de_page(AVERTISSEMENT)
