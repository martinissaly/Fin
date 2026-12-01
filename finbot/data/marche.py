"""Récupération de données de marché via yfinance (Yahoo Finance).

Les données Yahoo sont gratuites mais non officielles : elles peuvent être
incomplètes ou changer de format. Toujours vérifier les chiffres importants
dans les rapports annuels de l'entreprise.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Correspondance libellés Yahoo -> clés du format standard (plusieurs candidats possibles)
_CORRESPONDANCE = {
    "chiffre_affaires": ["Total Revenue", "Operating Revenue"],
    "cout_des_ventes": ["Cost Of Revenue", "Reconciled Cost Of Revenue"],
    "ebitda": ["EBITDA", "Normalized EBITDA"],
    "resultat_exploitation": ["Operating Income", "EBIT"],
    "charges_interets": ["Interest Expense", "Interest Expense Non Operating"],
    "resultat_net": ["Net Income", "Net Income Common Stockholders"],
    "total_actif": ["Total Assets"],
    "actif_courant": ["Current Assets"],
    "stocks": ["Inventory"],
    "creances_clients": ["Accounts Receivable", "Receivables"],
    "tresorerie": ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"],
    "capitaux_propres": ["Stockholders Equity", "Common Stock Equity"],
    "dette_financiere": ["Total Debt"],
    "passif_courant": ["Current Liabilities"],
    "dettes_fournisseurs": ["Accounts Payable", "Payables"],
    "flux_operationnels": ["Operating Cash Flow"],
    "capex": ["Capital Expenditure"],
}


def _extraire(tableaux: list[pd.DataFrame], candidats: list[str]) -> pd.Series | None:
    for t in tableaux:
        if t is None or t.empty:
            continue
        for c in candidats:
            if c in t.index:
                return t.loc[c]
    return None


def etats_financiers(ticker: str, unite: float = 1e6) -> tuple[pd.DataFrame, dict]:
    """Renvoie (états au format standard en millions, infos société)."""
    import yfinance as yf

    action = yf.Ticker(ticker)
    tableaux = [action.income_stmt, action.balance_sheet, action.cashflow]
    if all(t is None or t.empty for t in tableaux):
        raise ValueError(f"Aucune donnée financière trouvée pour « {ticker} ».")

    lignes = {}
    for cle, candidats in _CORRESPONDANCE.items():
        serie = _extraire(tableaux, candidats)
        if serie is not None:
            lignes[cle] = serie

    df = pd.DataFrame(lignes).T
    df.columns = [pd.Timestamp(c).year for c in df.columns]
    df = df.T.groupby(level=0).first().T  # une colonne par année
    df = df.apply(pd.to_numeric, errors="coerce") / unite
    df = df.sort_index(axis=1)
    if "capex" in df.index:
        df.loc["capex"] = df.loc["capex"].abs()  # Yahoo le donne en négatif
    if "charges_interets" in df.index:
        df.loc["charges_interets"] = df.loc["charges_interets"].abs()
    # On ne garde que les années où le chiffre d'affaires est connu
    if "chiffre_affaires" in df.index:
        df = df.loc[:, df.loc["chiffre_affaires"].notna()]

    try:
        info = action.info or {}
    except Exception:
        info = {}
    infos = {
        "nom": info.get("longName") or info.get("shortName") or ticker,
        "secteur": info.get("sector"),
        "industrie": info.get("industry"),
        "devise": info.get("financialCurrency") or info.get("currency"),
        "pays": info.get("country"),
        "capitalisation": info.get("marketCap"),
        "per": info.get("trailingPE"),
        "description": info.get("longBusinessSummary"),
    }
    return df, infos


def cours_historiques(tickers: list[str], periode: str = "3y") -> pd.DataFrame:
    """Cours de clôture ajustés, une colonne par ticker."""
    import yfinance as yf

    donnees = yf.download(tickers, period=periode, auto_adjust=True, progress=False)
    if donnees is None or donnees.empty:
        raise ValueError("Impossible de récupérer les cours.")
    prix = donnees["Close"] if "Close" in donnees else donnees
    if isinstance(prix, pd.Series):
        prix = prix.to_frame(tickers[0])
    return prix.dropna(how="all").ffill().dropna()


def cours_demo(n_jours: int = 756, graine: int = 4) -> pd.DataFrame:
    """Cours simulés (mouvement brownien géométrique) pour tester sans internet.

    Les actifs sont fictifs ; « Indice » sert d'indice de référence.
    """
    rng = np.random.default_rng(graine)
    # nom: (rendement annuel, volatilité totale, bêta marché, exposition au facteur « tech »)
    actifs = {
        "Tech A": (0.15, 0.32, 1.2, 0.20),
        "Tech B": (0.13, 0.30, 1.15, 0.19),
        "Banque C": (0.08, 0.24, 1.0, 0.0),
        "Énergie D": (0.06, 0.26, 0.6, 0.0),
        "Conso E": (0.08, 0.17, 0.6, 0.0),
        "Obligations F": (0.03, 0.06, -0.05, 0.0),
    }
    dt = 1 / 252
    vol_marche = 0.16
    marche = rng.normal(0, 1, n_jours)
    tech = rng.normal(0, 1, n_jours)
    dates = pd.bdate_range(end=pd.Timestamp("2026-11-20"), periods=n_jours)
    prix = {}
    for nom, (mu, sigma, beta, expo_tech) in actifs.items():
        part_marche = beta * vol_marche
        reste = max(sigma**2 - part_marche**2 - expo_tech**2, 1e-6)
        choc = part_marche * marche + expo_tech * tech + np.sqrt(reste) * rng.normal(0, 1, n_jours)
        log_r = (mu - 0.5 * sigma**2) * dt + choc * np.sqrt(dt)
        prix[nom] = 100 * np.exp(np.cumsum(log_r))
    log_m = (0.08 - 0.5 * vol_marche**2) * dt + vol_marche * marche * np.sqrt(dt)
    prix["Indice"] = 100 * np.exp(np.cumsum(log_m))
    return pd.DataFrame(prix, index=dates)
