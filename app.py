"""Point d'entrée de l'application : `streamlit run app.py`."""

import streamlit as st

st.set_page_config(page_title="FinBot Analyse", page_icon="📊", layout="wide")

pages = st.navigation([
    st.Page("vues/accueil.py", title="Accueil", icon="🏠", default=True),
    st.Page("vues/entreprise_cotee.py", title="Entreprise cotée", icon="🏢"),
    st.Page("vues/comptes_importes.py", title="Comptes importés", icon="📄"),
    st.Page("vues/portefeuille.py", title="Portefeuille", icon="📈"),
])
pages.run()
