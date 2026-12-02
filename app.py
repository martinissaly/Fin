"""Point d'entrée de l'application : `streamlit run app.py`."""

import streamlit as st

from finbot.style import appliquer_style

st.set_page_config(page_title="FinBot Analyse", layout="wide")
appliquer_style()

pages = st.navigation([
    st.Page("vues/accueil.py", title="Accueil", default=True),
    st.Page("vues/entreprise_cotee.py", title="Entreprise cotée"),
    st.Page("vues/comptes_importes.py", title="Comptes importés"),
    st.Page("vues/portefeuille.py", title="Portefeuille"),
], position="top")
pages.run()
