"""Diagnostic financier : transforme les ratios en constats et axes d'amélioration.

Le moteur est volontairement à base de règles explicites : chaque constat
peut être justifié (seuil, tendance), ce qui est plus défendable devant un jury
qu'une « boîte noire ».

ATTENTION : les seuils sont des repères généraux. Ils varient fortement selon
le secteur (une banque, un éditeur de logiciels et un industriel n'ont pas du
tout les mêmes normes). Comparer aux concurrents reste indispensable.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

NIVEAUX = {
    "point_fort": "Point fort",
    "vigilance": "Point de vigilance",
    "alerte": "Alerte",
}

CATEGORIES = ["Croissance", "Rentabilité", "Solvabilité", "Liquidité", "Efficacité", "Trésorerie"]


@dataclass
class Constat:
    categorie: str
    niveau: str  # point_fort | vigilance | alerte
    titre: str
    explication: str
    recommandation: str = ""

    @property
    def niveau_libelle(self) -> str:
        return NIVEAUX[self.niveau]


def _dernier(ratios: pd.DataFrame, cle: str) -> float:
    if cle not in ratios.index:
        return np.nan
    s = ratios.loc[cle].dropna()
    return float(s.iloc[-1]) if len(s) else np.nan


def _premier(ratios: pd.DataFrame, cle: str) -> float:
    if cle not in ratios.index:
        return np.nan
    s = ratios.loc[cle].dropna()
    return float(s.iloc[0]) if len(s) else np.nan


def _variation(ratios: pd.DataFrame, cle: str) -> float:
    """Écart entre la dernière et la première valeur disponibles."""
    return _dernier(ratios, cle) - _premier(ratios, cle)


def _pct(x: float) -> str:
    return f"{x * 100:.1f} %"


def diagnostiquer(etats: pd.DataFrame, ratios: pd.DataFrame) -> list[Constat]:
    c: list[Constat] = []
    annees = [a for a in ratios.columns if not ratios[a].isna().all()]
    periode = f"{annees[0]}-{annees[-1]}" if len(annees) > 1 else str(annees[-1]) if annees else ""

    # ---------------- Croissance ----------------
    ca = etats.loc["chiffre_affaires"].dropna()
    if len(ca) >= 2 and ca.iloc[0] > 0:
        n = len(ca) - 1
        tcam = (ca.iloc[-1] / ca.iloc[0]) ** (1 / n) - 1
        if tcam >= 0.08:
            c.append(Constat("Croissance", "point_fort", "Croissance soutenue",
                             f"Le chiffre d'affaires progresse de {_pct(tcam)} par an en moyenne sur {periode}."))
        elif tcam < 0:
            c.append(Constat("Croissance", "alerte", "Chiffre d'affaires en recul",
                             f"Le chiffre d'affaires baisse de {_pct(-tcam)} par an en moyenne sur {periode}.",
                             "Identifier les segments ou zones en déclin, revoir le positionnement prix/produit "
                             "et étudier des relais de croissance (nouveaux marchés, offres, acquisitions ciblées)."))
        croissances = ratios.loc["croissance_ca"].dropna()
        if len(croissances) >= 3 and croissances.iloc[-1] < croissances.iloc[:-1].mean() / 2 and croissances.iloc[-1] < 0.05:
            c.append(Constat("Croissance", "vigilance", "Ralentissement de la croissance",
                             f"Croissance de {_pct(croissances.iloc[-1])} la dernière année contre "
                             f"{_pct(croissances.iloc[:-1].mean())} en moyenne auparavant.",
                             "Analyser si le ralentissement est conjoncturel (marché) ou structurel (perte de "
                             "parts de marché) en comparant avec la croissance des concurrents."))

    # ---------------- Rentabilité ----------------
    mo = _dernier(ratios, "marge_operationnelle")
    d_mo = _variation(ratios, "marge_operationnelle")
    d_mb = _variation(ratios, "marge_brute")
    if not np.isnan(mo):
        if mo >= 0.15:
            c.append(Constat("Rentabilité", "point_fort", "Marge opérationnelle élevée",
                             f"La marge opérationnelle atteint {_pct(mo)}, signe d'un bon pouvoir de prix "
                             "ou d'une structure de coûts maîtrisée."))
        elif mo < 0.05:
            c.append(Constat("Rentabilité", "alerte", "Marge opérationnelle faible",
                             f"La marge opérationnelle n'est que de {_pct(mo)} : peu de marge de manœuvre "
                             "en cas de hausse des coûts ou de baisse d'activité.",
                             "Travailler le mix produit vers les offres les plus rentables et mener une revue "
                             "des coûts fixes (frais de structure, achats)."))
    if not np.isnan(d_mo) and d_mo <= -0.02:
        if not np.isnan(d_mb) and d_mb <= -0.02:
            reco = ("Renégocier les achats, répercuter l'inflation dans les prix de vente et revoir les contrats "
                    "peu rentables (la marge brute recule aussi : le problème vient du coût des ventes ou des prix).")
        else:
            reco = ("Lancer un plan d'efficacité opérationnelle : maîtrise des frais généraux, mutualisation des "
                    "fonctions support (la marge brute résiste : ce sont plutôt les frais de structure qui pèsent).")
        c.append(Constat("Rentabilité", "vigilance" if d_mo > -0.05 else "alerte", "Érosion de la marge opérationnelle",
                         f"La marge opérationnelle a perdu {abs(d_mo) * 100:.1f} points sur {periode}.", reco))

    roe = _dernier(ratios, "roe")
    if not np.isnan(roe):
        mn, rot = _dernier(ratios, "marge_nette"), _dernier(ratios, "rotation_actif")
        levier_cp = 1 / _dernier(ratios, "autonomie_financiere")
        dupont = (f" Décomposition DuPont : marge nette {_pct(mn)} × rotation de l'actif {rot:.2f} "
                  f"× multiplicateur de fonds propres {levier_cp:.2f}.") if not np.isnan(levier_cp) else ""
        if roe >= 0.15:
            c.append(Constat("Rentabilité", "point_fort", "Bonne rentabilité pour l'actionnaire",
                             f"Le ROE atteint {_pct(roe)}.{dupont}"))
        elif roe < 0:
            c.append(Constat("Rentabilité", "alerte", "Rentabilité des capitaux propres négative",
                             f"Le ROE est de {_pct(roe)} : l'entreprise détruit de la valeur pour ses actionnaires.{dupont}",
                             "Prioriser le retour à l'équilibre (restructuration, cession d'activités déficitaires)."))
        elif roe < 0.08:
            c.append(Constat("Rentabilité", "vigilance", "Rentabilité des capitaux propres modeste",
                             f"Le ROE de {_pct(roe)} est probablement inférieur au coût des fonds propres "
                             f"(souvent 8-10 %).{dupont}",
                             "Agir sur le levier le plus faible de la décomposition DuPont : marge (prix, coûts) "
                             "ou rotation de l'actif (céder les actifs peu productifs, réduire le BFR)."))

    # ---------------- Solvabilité ----------------
    lev = _dernier(ratios, "levier")
    d_lev = _variation(ratios, "levier")
    if not np.isnan(lev):
        if lev < 0:
            c.append(Constat("Solvabilité", "point_fort", "Trésorerie nette positive",
                             "La trésorerie dépasse la dette financière : bilan très solide."))
        elif lev < 1:
            c.append(Constat("Solvabilité", "point_fort", "Endettement faible",
                             f"La dette nette représente {lev:.1f} année d'EBITDA."))
        elif lev > 3.5:
            c.append(Constat("Solvabilité", "alerte", "Endettement élevé",
                             f"La dette nette atteint {lev:.1f}x l'EBITDA (au-delà de 3-3,5x, les prêteurs "
                             "deviennent exigeants et les covenants bancaires peuvent être menacés).",
                             "Prioriser le désendettement : affecter le free cash-flow au remboursement, limiter "
                             "les dividendes, envisager des cessions d'actifs non stratégiques."))
        elif lev > 2.5:
            c.append(Constat("Solvabilité", "vigilance", "Endettement à surveiller",
                             f"La dette nette atteint {lev:.1f}x l'EBITDA.",
                             "Éviter de nouvelles acquisitions financées par dette tant que le levier n'est pas "
                             "revenu sous 2,5x."))
        if not np.isnan(d_lev) and d_lev >= 1:
            c.append(Constat("Solvabilité", "vigilance", "Levier en forte hausse",
                             f"Le ratio dette nette / EBITDA a augmenté de {d_lev:.1f} points sur {periode}.",
                             "Vérifier si la dette a financé des investissements rentables (croissance future) ou "
                             "simplement compensé une baisse de la génération de cash."))

    cov = _dernier(ratios, "couverture_interets")
    if not np.isnan(cov):
        if cov < 3:
            c.append(Constat("Solvabilité", "alerte", "Couverture des intérêts insuffisante",
                             f"Le résultat d'exploitation ne couvre que {cov:.1f} fois les charges d'intérêts.",
                             "Réduire la dette ou la refinancer à taux fixe pour limiter l'exposition à la hausse des taux."))
        elif cov < 5:
            c.append(Constat("Solvabilité", "vigilance", "Charge d'intérêts pesante",
                             f"Couverture des intérêts de {cov:.1f}x : une baisse de résultat réduirait vite la marge de sécurité.",
                             "Surveiller l'échéancier de la dette et la part à taux variable."))
        elif cov > 10:
            c.append(Constat("Solvabilité", "point_fort", "Intérêts largement couverts",
                             f"Le résultat d'exploitation couvre {cov:.0f} fois les charges d'intérêts."))

    # ---------------- Liquidité ----------------
    liq = _dernier(ratios, "liquidite_generale")
    if not np.isnan(liq):
        if liq < 1:
            c.append(Constat("Liquidité", "alerte", "Liquidité insuffisante",
                             f"L'actif courant ne couvre que {liq:.2f}x les dettes à court terme.",
                             "Sécuriser des lignes de crédit, allonger la maturité de la dette et accélérer "
                             "l'encaissement des créances."))
        elif liq < 1.2:
            c.append(Constat("Liquidité", "vigilance", "Liquidité tendue",
                             f"Ratio de liquidité générale de {liq:.2f}x.",
                             "Maintenir un matelas de trésorerie et suivre un plan de trésorerie mensuel."))
        elif liq > 1.5:
            c.append(Constat("Liquidité", "point_fort", "Bonne liquidité",
                             f"Ratio de liquidité générale de {liq:.2f}x."))

    # ---------------- Efficacité (BFR) ----------------
    dso, d_dso = _dernier(ratios, "dso"), _variation(ratios, "dso")
    if not np.isnan(dso):
        if dso > 90:
            c.append(Constat("Efficacité", "alerte", "Délai de paiement clients très long",
                             f"Les clients paient en {dso:.0f} jours en moyenne.",
                             "Renforcer le recouvrement (relances, pénalités de retard), proposer un escompte pour "
                             "paiement anticipé, étudier l'affacturage."))
        elif dso > 60 or (not np.isnan(d_dso) and d_dso > 10):
            c.append(Constat("Efficacité", "vigilance", "Délai clients en dégradation" if d_dso > 10 else "Délai clients élevé",
                             f"Délai clients de {dso:.0f} jours ({d_dso:+.0f} j sur {periode}). Plus il s'allonge, "
                             "plus l'entreprise finance ses clients avec sa propre trésorerie.",
                             "Revoir les conditions de paiement accordées et le processus de facturation/relance."))
    dio, d_dio = _dernier(ratios, "dio"), _variation(ratios, "dio")
    if not np.isnan(d_dio) and d_dio > 10:
        c.append(Constat("Efficacité", "vigilance", "Stocks en hausse plus rapide que l'activité",
                         f"Les stocks représentent {dio:.0f} jours de CA ({d_dio:+.0f} j sur {periode}).",
                         "Optimiser la gestion des stocks (prévision de la demande, réduction des références "
                         "à faible rotation, flux tendus)."))
    rot, d_rot = _dernier(ratios, "rotation_actif"), _variation(ratios, "rotation_actif")
    if not np.isnan(d_rot) and d_rot < -0.1:
        c.append(Constat("Efficacité", "vigilance", "Actif de moins en moins productif",
                         f"Chaque euro d'actif génère {rot:.2f} € de CA ({d_rot:+.2f} sur {periode}).",
                         "Vérifier la rentabilité des investissements récents et identifier les actifs sous-utilisés."))

    # ---------------- Trésorerie ----------------
    fcf = ratios.loc["fcf"].dropna() if "fcf" in ratios.index else pd.Series(dtype=float)
    if len(fcf):
        if fcf.iloc[-1] < 0:
            c.append(Constat("Trésorerie", "alerte", "Free cash-flow négatif",
                             f"L'entreprise a consommé {abs(fcf.iloc[-1]):.0f} M de trésorerie la dernière année "
                             "après investissements.",
                             "Revoir le programme d'investissements (prioriser les projets au meilleur retour) et "
                             "réduire le besoin en fonds de roulement."))
        elif len(fcf) >= 3 and fcf.iloc[-1] < fcf.iloc[0] * 0.6:
            c.append(Constat("Trésorerie", "vigilance", "Génération de cash en baisse",
                             f"Le free cash-flow est passé de {fcf.iloc[0]:.0f} à {fcf.iloc[-1]:.0f} M sur {periode}.",
                             "Le cash est ce qui rembourse la dette et paie les dividendes : identifier si la baisse "
                             "vient des marges, du BFR ou des investissements."))
        elif _dernier(ratios, "marge_fcf") > 0.08:
            c.append(Constat("Trésorerie", "point_fort", "Forte génération de cash",
                             f"Marge de free cash-flow de {_pct(_dernier(ratios, 'marge_fcf'))}."))
    conv = _dernier(ratios, "conversion_cash")
    if not np.isnan(conv) and 0 <= conv < 0.5 and len(fcf) and fcf.iloc[-1] >= 0:
        c.append(Constat("Trésorerie", "vigilance", "Faible conversion du résultat en cash",
                         f"Seulement {conv * 100:.0f} % du résultat net se transforme en free cash-flow.",
                         "Un écart durable entre bénéfice et cash doit être expliqué (BFR, investissements lourds, "
                         "qualité des résultats comptables)."))

    # Dette qui croît plus vite que l'activité
    if "dette_financiere" in etats.index:
        dette = etats.loc["dette_financiere"].dropna()
        if len(dette) >= 2 and len(ca) >= 2 and dette.iloc[0] > 0:
            g_dette = dette.iloc[-1] / dette.iloc[0] - 1
            g_ca = ca.iloc[-1] / ca.iloc[0] - 1
            if g_dette > g_ca + 0.25:
                c.append(Constat("Solvabilité", "vigilance", "La dette croît plus vite que l'activité",
                                 f"Dette financière {g_dette * 100:+.0f} % contre chiffre d'affaires {g_ca * 100:+.0f} % sur {periode}.",
                                 "Fixer un objectif de levier maximal et conditionner les nouveaux investissements "
                                 "à leur rentabilité attendue."))

    ordre = {"alerte": 0, "vigilance": 1, "point_fort": 2}
    return sorted(c, key=lambda x: (ordre[x.niveau], CATEGORIES.index(x.categorie)))


def scores_par_categorie(constats: list[Constat]) -> dict[str, int]:
    """Score simple de 0 à 100 par catégorie (50 = neutre)."""
    poids = {"point_fort": 20, "vigilance": -15, "alerte": -30}
    scores = {cat: 50 for cat in CATEGORIES}
    for k in constats:
        scores[k.categorie] += poids[k.niveau]
    return {cat: int(np.clip(s, 0, 100)) for cat, s in scores.items()}


def synthese(constats: list[Constat]) -> str:
    n_a = sum(k.niveau == "alerte" for k in constats)
    n_v = sum(k.niveau == "vigilance" for k in constats)
    n_f = sum(k.niveau == "point_fort" for k in constats)
    if n_a >= 3:
        ton = "La situation financière présente des fragilités importantes."
    elif n_a >= 1 or n_v >= 3:
        ton = "La situation financière est globalement correcte mais plusieurs signaux méritent attention."
    else:
        ton = "La situation financière apparaît saine."
    return f"{ton} {n_f} point(s) fort(s), {n_v} point(s) de vigilance, {n_a} alerte(s)."


def _liste(elements: list[str]) -> str:
    if len(elements) <= 1:
        return "".join(elements)
    return ", ".join(elements[:-1]) + " et " + elements[-1]


def synthese_redigee(etats: pd.DataFrame, ratios: pd.DataFrame, constats: list[Constat],
                     nom: str, devise: str = "M€") -> str:
    """Paragraphe de synthèse rédigé, dans le style d'une note d'analyste."""
    phrases = []
    ca = etats.loc["chiffre_affaires"].dropna()
    if len(ca) >= 2 and ca.iloc[0] > 0:
        tcam = (ca.iloc[-1] / ca.iloc[0]) ** (1 / (len(ca) - 1)) - 1
        sens = "progresse" if tcam >= 0 else "recule"
        montant = f"{ca.iloc[-1]:,.0f}".replace(",", "\u202f")
        phrases.append(f"Entre {ca.index[0]} et {ca.index[-1]}, le chiffre d'affaires de {nom} {sens} de "
                       f"{abs(tcam) * 100:.1f} % par an en moyenne, pour atteindre {montant} {devise}.")
    mo, d_mo = _dernier(ratios, "marge_operationnelle"), _variation(ratios, "marge_operationnelle")
    if not np.isnan(mo):
        tendance = ""
        if not np.isnan(d_mo) and abs(d_mo) >= 0.005:
            tendance = (f", en {'baisse' if d_mo < 0 else 'hausse'} de {abs(d_mo) * 100:.1f} points "
                        "sur la période")
        phrases.append(f"La marge d'exploitation s'établit à {mo * 100:.1f} %{tendance}.")
    lev = _dernier(ratios, "levier")
    if not np.isnan(lev):
        if lev < 0:
            phrases.append("La société dispose d'une trésorerie nette positive.")
        else:
            phrases.append(f"La dette nette représente {lev:.1f} fois l'EBITDA.")

    faibles = [k.titre[0].lower() + k.titre[1:] for k in constats if k.niveau in ("alerte", "vigilance")]
    forts = [k.titre[0].lower() + k.titre[1:] for k in constats if k.niveau == "point_fort"]
    if faibles:
        phrases.append(f"Les principaux points d'attention portent sur : {_liste(faibles[:3])}.")
    if forts:
        phrases.append(f"La société peut s'appuyer sur : {_liste(forts[:2])}.")
    if not faibles:
        phrases.append("Aucune fragilité notable n'est détectée par les règles d'analyse.")
    return " ".join(phrases)
