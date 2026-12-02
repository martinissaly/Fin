import streamlit as st

from finbot.data.loader import charger_exemple
from finbot.data.marche import etats_financiers
from finbot.style import pied_de_page, titre_page
from finbot.ui import AVERTISSEMENT, analyse_entreprise

titre_page("Entreprise cotée", "Analyse des états financiers à partir du code Yahoo Finance de la société.")


@st.cache_data(ttl=3600, show_spinner="Récupération des états financiers…")
def _charger(ticker: str):
    return etats_financiers(ticker)


col1, col2, col3 = st.columns([2, 1, 1])
ticker = col1.text_input("Ticker", value="", placeholder="ex. AIR.PA", label_visibility="collapsed",
                         help="Suffixes : .PA Paris, .DE Francfort, .AS Amsterdam, .L Londres, aucun pour les États-Unis.")
lancer = col2.button("Analyser", type="primary", width="stretch")
demo = col3.button("Exemple fictif", width="stretch",
                   help="Analyse une entreprise fictive, sans connexion internet")

if demo:
    st.session_state["cotee"] = ("demo", None)
elif lancer and ticker.strip():
    st.session_state["cotee"] = ("ticker", ticker.strip().upper())

choix = st.session_state.get("cotee")
if choix is None:
    st.info("Entrez un ticker puis cliquez sur **Analyser**, ou essayez l'exemple fictif.")
elif choix[0] == "demo":
    analyse_entreprise(charger_exemple(), "Exemple Industrie SA (fictive)", "M€", "données fictives")
else:
    try:
        etats, infos = _charger(choix[1])
    except Exception as e:  # réseau, ticker inconnu, format Yahoo modifié…
        st.error(f"Impossible d'analyser « {choix[1]} » : {e}")
        st.stop()
    if etats.shape[1] < 2:
        st.warning("Moins de deux années de données disponibles : l'analyse des tendances sera limitée.")
    devise = f"M {infos.get('devise') or ''}".strip()
    contexte = " · ".join(x for x in [infos.get("secteur"), infos.get("industrie"), infos.get("pays")] if x)
    if contexte:
        st.caption(contexte)
    if infos.get("description"):
        with st.expander("Activité de l'entreprise"):
            st.write(infos["description"])
    analyse_entreprise(etats, infos.get("nom") or choix[1], devise,
                       "Yahoo Finance (à recouper avec le rapport annuel)")

pied_de_page(AVERTISSEMENT)
