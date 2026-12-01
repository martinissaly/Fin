"""Analyse de portefeuille : performance, risque, diversification, optimisation.

Conventions : rendements journaliers simples, annualisation sur 252 jours de
bourse, taux sans risque annuel passé en paramètre.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .diagnostic import Constat

JOURS = 252


@dataclass
class Indicateurs:
    rendement_annuel: float
    volatilite: float
    sharpe: float
    sortino: float
    max_drawdown: float
    var_95: float  # perte journalière dépassée 5 % du temps (valeur positive)
    cvar_95: float  # perte moyenne au-delà de la VaR
    beta: float | None = None


def rendements(prix: pd.DataFrame) -> pd.DataFrame:
    return prix.pct_change().dropna(how="all").fillna(0)


def rendements_portefeuille(r: pd.DataFrame, poids: pd.Series) -> pd.Series:
    """Portefeuille rebalancé quotidiennement (hypothèse simplificatrice)."""
    return r[poids.index].mul(poids, axis=1).sum(axis=1)


def drawdown(r: pd.Series) -> pd.Series:
    valeur = (1 + r).cumprod()
    return valeur / valeur.cummax() - 1


def indicateurs(r: pd.Series, taux_sans_risque: float = 0.02, r_indice: pd.Series | None = None) -> Indicateurs:
    rend = (1 + r).prod() ** (JOURS / len(r)) - 1
    vol = r.std() * np.sqrt(JOURS)
    neg = r[r < 0].std() * np.sqrt(JOURS)
    var = -np.percentile(r, 5)
    cvar = -r[r <= -var].mean()
    beta = None
    if r_indice is not None:
        aligne = pd.concat([r, r_indice], axis=1).dropna()
        beta = float(np.cov(aligne.iloc[:, 0], aligne.iloc[:, 1])[0, 1] / aligne.iloc[:, 1].var())
    return Indicateurs(
        rendement_annuel=float(rend),
        volatilite=float(vol),
        sharpe=float((rend - taux_sans_risque) / vol) if vol else np.nan,
        sortino=float((rend - taux_sans_risque) / neg) if neg else np.nan,
        max_drawdown=float(drawdown(r).min()),
        var_95=float(var),
        cvar_95=float(cvar),
        beta=beta,
    )


def contributions_risque(r: pd.DataFrame, poids: pd.Series) -> pd.Series:
    """Part de chaque actif dans la variance totale du portefeuille (somme = 1)."""
    cov = r[poids.index].cov().values * JOURS
    w = poids.values
    var_p = w @ cov @ w
    return pd.Series(w * (cov @ w) / var_p, index=poids.index)


def optimiser(r: pd.DataFrame, objectif: str = "sharpe", taux_sans_risque: float = 0.02,
              poids_max: float = 0.4) -> pd.Series:
    """Poids optimaux long-only. objectif : 'sharpe' ou 'variance_min'."""
    mu = r.mean().values * JOURS
    cov = r.cov().values * JOURS
    n = len(mu)

    def vol(w):
        return np.sqrt(w @ cov @ w)

    if objectif == "sharpe":
        fonction = lambda w: -(w @ mu - taux_sans_risque) / vol(w)  # noqa: E731
    else:
        fonction = vol
    borne = max(poids_max, 1 / n)
    res = minimize(fonction, np.full(n, 1 / n), method="SLSQP",
                   bounds=[(0, borne)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}])
    w = np.clip(res.x, 0, None)
    return pd.Series(w / w.sum(), index=r.columns)


def frontiere_efficiente(r: pd.DataFrame, n_points: int = 30, poids_max: float = 1.0) -> pd.DataFrame:
    """Points (volatilité, rendement) de la frontière efficiente long-only."""
    mu = r.mean().values * JOURS
    cov = r.cov().values * JOURS
    n = len(mu)
    w_min = optimiser(r, "variance_min", poids_max=poids_max).values
    cibles = np.linspace(w_min @ mu, mu.max() * 0.98 if poids_max >= 1 else mu.max() * 0.9, n_points)
    points = []
    for cible in cibles:
        res = minimize(lambda w: w @ cov @ w, np.full(n, 1 / n), method="SLSQP",
                       bounds=[(0, poids_max)] * n,
                       constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1},
                                    {"type": "eq", "fun": lambda w, c=cible: w @ mu - c}])
        if res.success:
            points.append((np.sqrt(res.x @ cov @ res.x), cible))
    return pd.DataFrame(points, columns=["volatilite", "rendement"])


def position(r: pd.DataFrame, poids: pd.Series) -> tuple[float, float]:
    """(volatilité, rendement espéré) annualisés au sens moyenne-variance."""
    mu = r[poids.index].mean() * JOURS
    cov = r[poids.index].cov() * JOURS
    return float(np.sqrt(poids @ cov @ poids)), float(poids @ mu)


def diagnostiquer_portefeuille(r: pd.DataFrame, poids: pd.Series, ind: Indicateurs,
                               poids_opt: pd.Series, taux_sans_risque: float = 0.02) -> list[Constat]:
    c: list[Constat] = []

    # Concentration (indice de Herfindahl -> nombre effectif de lignes)
    n_effectif = 1 / (poids**2).sum()
    if poids.max() > 0.35:
        c.append(Constat("Diversification", "alerte", "Portefeuille concentré",
                         f"« {poids.idxmax()} » pèse {poids.max() * 100:.0f} % du portefeuille "
                         f"(nombre effectif de lignes : {n_effectif:.1f}).",
                         "Plafonner chaque ligne (par exemple à 20-25 %) pour limiter l'impact d'un événement "
                         "spécifique à une seule entreprise."))
    elif n_effectif >= 5:
        c.append(Constat("Diversification", "point_fort", "Bonne répartition des poids",
                         f"Nombre effectif de lignes : {n_effectif:.1f}."))

    # Corrélations
    corr = r[poids.index].corr()
    paires = [(a, b, corr.loc[a, b]) for i, a in enumerate(corr.index) for b in corr.columns[i + 1:]]
    fortes = [p for p in paires if p[2] > 0.7]
    if fortes:
        a, b, v = max(fortes, key=lambda p: p[2])
        c.append(Constat("Diversification", "vigilance", "Actifs très corrélés",
                         f"{len(fortes)} paire(s) ont une corrélation supérieure à 0,7 (max : {a} / {b} = {v:.2f}). "
                         "Ces lignes se comportent presque comme un seul actif.",
                         "Remplacer une partie de ces lignes par des actifs d'autres secteurs, zones géographiques "
                         "ou classes d'actifs (obligations, matières premières)."))
    moy = np.mean([p[2] for p in paires]) if paires else np.nan
    if not np.isnan(moy) and moy < 0.3:
        c.append(Constat("Diversification", "point_fort", "Actifs peu corrélés entre eux",
                         f"Corrélation moyenne de {moy:.2f} : la diversification réduit réellement le risque."))

    # Contribution au risque disproportionnée
    contrib = contributions_risque(r, poids)
    ecart = contrib - poids
    if ecart.max() > 0.1:
        actif = ecart.idxmax()
        c.append(Constat("Risque", "vigilance", "Risque concentré sur un actif",
                         f"« {actif} » représente {poids[actif] * 100:.0f} % du capital mais "
                         f"{contrib[actif] * 100:.0f} % du risque du portefeuille.",
                         f"Réduire le poids de « {actif} » ou le compenser par un actif moins corrélé."))

    # Rendement / risque
    if ind.sharpe < 0.3:
        c.append(Constat("Performance", "vigilance" if ind.sharpe >= 0 else "alerte", "Rendement ajusté du risque faible",
                         f"Ratio de Sharpe de {ind.sharpe:.2f} : le portefeuille rémunère mal le risque pris.",
                         "Comparer à un simple ETF indiciel : s'il fait mieux à risque égal, la sélection "
                         "actuelle n'apporte pas de valeur."))
    elif ind.sharpe > 0.8:
        c.append(Constat("Performance", "point_fort", "Bon rendement ajusté du risque",
                         f"Ratio de Sharpe de {ind.sharpe:.2f}."))

    if ind.max_drawdown < -0.30:
        c.append(Constat("Risque", "alerte", "Pertes maximales importantes",
                         f"Le portefeuille a perdu jusqu'à {abs(ind.max_drawdown) * 100:.0f} % depuis un plus haut.",
                         "Vérifier que ce niveau de perte est compatible avec l'horizon et la tolérance au risque "
                         "de l'investisseur ; ajouter des actifs défensifs si besoin."))

    # Comparaison avec le portefeuille optimisé
    ind_opt = indicateurs(rendements_portefeuille(r, poids_opt), taux_sans_risque)
    if ind_opt.sharpe - ind.sharpe > 0.15:
        principaux = (poids_opt - poids).sort_values()
        baisse, hausse = principaux.index[0], principaux.index[-1]
        c.append(Constat("Optimisation", "vigilance", "Allocation améliorable",
                         f"Sur l'historique étudié, une allocation optimisée aurait obtenu un Sharpe de "
                         f"{ind_opt.sharpe:.2f} contre {ind.sharpe:.2f}.",
                         f"Piste principale : réduire « {baisse} » et renforcer « {hausse} ». Attention : "
                         "l'optimisation sur le passé ne garantit rien pour l'avenir, à utiliser comme "
                         "indication, pas comme vérité."))

    ordre = {"alerte": 0, "vigilance": 1, "point_fort": 2}
    return sorted(c, key=lambda x: ordre[x.niveau])
