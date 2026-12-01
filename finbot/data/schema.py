"""Format standard des états financiers utilisé dans tout le projet.

Toutes les sources (yfinance, fichier CSV/Excel importé, données de démo) sont
converties vers ce format : un DataFrame dont l'index contient les clés
ci-dessous et dont les colonnes sont les années (int), triées par ordre croissant.
Les montants sont exprimés dans une même unité (ex. millions d'euros).
"""

POSTES = {
    # Compte de résultat
    "chiffre_affaires": "Chiffre d'affaires",
    "cout_des_ventes": "Coût des ventes",
    "ebitda": "EBITDA",
    "resultat_exploitation": "Résultat d'exploitation (EBIT)",
    "charges_interets": "Charges d'intérêts",
    "resultat_net": "Résultat net",
    # Bilan
    "total_actif": "Total actif",
    "actif_courant": "Actif courant",
    "stocks": "Stocks",
    "creances_clients": "Créances clients",
    "tresorerie": "Trésorerie",
    "capitaux_propres": "Capitaux propres",
    "dette_financiere": "Dette financière",
    "passif_courant": "Passif courant",
    "dettes_fournisseurs": "Dettes fournisseurs",
    # Flux de trésorerie
    "flux_operationnels": "Flux de trésorerie opérationnels",
    "capex": "Investissements (capex, montant positif)",
}

# Postes indispensables pour qu'une analyse ait du sens
POSTES_OBLIGATOIRES = ["chiffre_affaires", "resultat_net", "total_actif", "capitaux_propres"]
