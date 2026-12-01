import numpy as np
import pandas as pd
import pytest

from finbot.analysis import portefeuille as pf
from finbot.analysis.diagnostic import diagnostiquer, scores_par_categorie
from finbot.analysis.ratios import calculer_ratios
from finbot.data.loader import charger_exemple, normaliser_etats
from finbot.data.marche import cours_demo


@pytest.fixture
def etats():
    return charger_exemple()


def test_ratios_valeurs_connues(etats):
    r = calculer_ratios(etats)
    # Marge nette 2025 = 47 / 1590
    assert r.loc["marge_nette", 2025] == pytest.approx(47 / 1590)
    # Dette nette 2025 = 720 - 80
    assert r.loc["dette_nette", 2025] == pytest.approx(640)
    # Levier = dette nette / EBITDA
    assert r.loc["levier", 2025] == pytest.approx(640 / 192)
    # FCF = flux opérationnels - capex
    assert r.loc["fcf", 2025] == pytest.approx(104 - 120)
    # Pas de croissance pour la première année
    assert np.isnan(r.loc["croissance_ca", 2021])


def test_ratio_manquant_ne_plante_pas(etats):
    r = calculer_ratios(etats.drop(index=["stocks", "ebitda"]))
    assert r.loc["levier"].isna().all()
    assert r.loc["marge_nette"].notna().all()


def test_diagnostic_detecte_les_problemes_de_l_exemple(etats):
    constats = diagnostiquer(etats, calculer_ratios(etats))
    titres = {k.titre for k in constats}
    assert "Free cash-flow négatif" in titres
    assert "Érosion de la marge opérationnelle" in titres
    assert all(k.recommandation for k in constats if k.niveau != "point_fort")
    scores = scores_par_categorie(constats)
    assert all(0 <= s <= 100 for s in scores.values())


def test_postes_obligatoires():
    brut = pd.DataFrame({"poste": ["chiffre_affaires"], "2024": [100]})
    with pytest.raises(ValueError):
        normaliser_etats(brut)


def test_libelles_acceptes():
    brut = pd.DataFrame({"poste": ["Chiffre d'affaires", "Résultat net", "Total actif", "Capitaux propres"],
                         "2023": [100, 10, 200, 80], "2024": [110, 12, 210, 90]})
    df = normaliser_etats(brut)
    assert list(df.columns) == [2023, 2024]
    assert "chiffre_affaires" in df.index


@pytest.fixture
def rendements():
    r = pf.rendements(cours_demo())
    return r.drop(columns="Indice"), r["Indice"]


def test_optimisation_respecte_les_contraintes(rendements):
    r, _ = rendements
    w = pf.optimiser(r, "sharpe", poids_max=0.4)
    assert w.sum() == pytest.approx(1, abs=1e-6)
    assert (w >= -1e-9).all() and (w <= 0.4 + 1e-6).all()


def test_contributions_risque_somme_a_un(rendements):
    r, _ = rendements
    poids = pd.Series(1 / r.shape[1], index=r.columns)
    assert pf.contributions_risque(r, poids).sum() == pytest.approx(1)


def test_beta_indice_sur_lui_meme(rendements):
    _, indice = rendements
    assert pf.indicateurs(indice, 0.02, indice).beta == pytest.approx(1)


def test_variance_min_moins_risquee_que_equipondere(rendements):
    r, _ = rendements
    eq = pd.Series(1 / r.shape[1], index=r.columns)
    w = pf.optimiser(r, "variance_min", poids_max=1.0)
    assert pf.position(r, w)[0] <= pf.position(r, eq)[0] + 1e-9
