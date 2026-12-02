from pathlib import Path

import streamlit as st

from finbot.data.loader import DOSSIER_EXEMPLES, charger_exemple, charger_fichier
from finbot.data.schema import POSTES, POSTES_OBLIGATOIRES
from finbot.style import pied_de_page, titre_page
from finbot.ui import AVERTISSEMENT, analyse_entreprise

titre_page("Comptes importés", "Analyse à partir d'un bilan et d'un compte de résultat fournis au format CSV ou Excel.")

with st.expander("Format du fichier attendu", expanded=False):
    st.markdown("Une ligne par poste, une colonne par année. Montants dans une même unité (ex. M€). "
                "Les postes obligatoires sont marqués d'une étoile ; les autres améliorent l'analyse.")
    st.table({"Clé (colonne `poste`)": list(POSTES),
              "Signification": [v + (" *" if k in POSTES_OBLIGATOIRES else "") for k, v in POSTES.items()]})
    modele = (Path(DOSSIER_EXEMPLES) / "comptes_exemple.csv").read_text(encoding="utf-8")
    st.download_button("Télécharger le modèle (CSV)", modele, file_name="modele_comptes.csv",
                       icon=":material/download:")

col1, col2 = st.columns([3, 1])
fichier = col1.file_uploader("Fichier CSV ou Excel", type=["csv", "xlsx", "xls"])
nom = col2.text_input("Nom de l'entreprise", value="Mon entreprise")
unite = col2.text_input("Unité des montants", value="M€")
exemple = st.button("Utiliser l'exemple fictif")

if fichier is not None:
    try:
        etats = charger_fichier(fichier, fichier.name)
    except Exception as e:
        st.error(f"Fichier illisible : {e}")
        st.stop()
    analyse_entreprise(etats, nom, unite, "comptes fournis par l'utilisateur")
elif exemple or st.session_state.get("comptes_exemple"):
    st.session_state["comptes_exemple"] = True
    analyse_entreprise(charger_exemple(), "Exemple Industrie SA (fictive)", "M€", "données fictives")
else:
    st.info("Importez un fichier ou utilisez l'exemple pour voir le résultat.")

pied_de_page(AVERTISSEMENT)
