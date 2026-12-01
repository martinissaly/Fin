# 📊 FinBot Analyse

> Un assistant d'analyse financière en Python qui **calcule les indicateurs clés, génère des graphiques interactifs et propose des axes d'amélioration argumentés**, pour une entreprise ou un portefeuille d'investissement.

<!-- Remplace ce lien quand l'appli sera déployée sur Streamlit Community Cloud -->
**🔗 Démo en ligne :** *https://martinfin.streamlit.app/portefeuille*

![Aperçu de l'analyse d'entreprise](docs/apercu_entreprise.png)

## Fonctionnalités

| Module | Entrée | Ce que produit le bot |
|---|---|---|
| 🏢 **Entreprise cotée** | Un ticker (`AIR.PA`, `MC.PA`, `AAPL`…) | États financiers via Yahoo Finance, ~20 ratios sur 4-5 ans, diagnostic, graphiques, rapport |
| 📄 **Comptes importés** | Un fichier CSV/Excel (bilan + compte de résultat) | Même analyse, pour une PME non cotée ou un cas d'étude |
| 📈 **Portefeuille** | Des tickers et leurs poids | Performance, volatilité, Sharpe, VaR/CVaR, drawdown, bêta, corrélations, contribution au risque, frontière efficiente et allocation optimisée |

Chaque analyse se termine par une liste de **constats classés (alerte, vigilance, point fort)** avec, pour chaque problème, un **axe d'amélioration** concret, ainsi qu'un **rapport Markdown téléchargeable**.

![Aperçu de l'optimisation de portefeuille](docs/apercu_portefeuille.png)

## Installation et lancement

```bash
git clone https://github.com/<ton-pseudo>/finbot-analyse.git
cd finbot-analyse
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Les boutons **« Exemple fictif »** et le mode **« Démo »** du portefeuille fonctionnent sans connexion internet.

Tests : `pytest`

## Méthodologie

### Analyse d'entreprise

**Ratios calculés** (`finbot/analysis/ratios.py`)

- **Croissance** : variation annuelle du chiffre d'affaires, taux de croissance annuel moyen.
- **Rentabilité** : marges brute, d'EBITDA, opérationnelle et nette ; ROE, ROA, avec la décomposition DuPont (ROE = marge nette × rotation de l'actif × levier).
- **Solvabilité** : dette nette, gearing, dette nette / EBITDA, couverture des intérêts, autonomie financière.
- **Liquidité** : ratios de liquidité générale et réduite.
- **Efficacité (BFR)** : délais clients, stocks et fournisseurs exprimés en jours de CA, rotation de l'actif.
- **Trésorerie** : free cash-flow (flux opérationnels moins capex), marge de FCF, conversion du résultat en cash.

**Diagnostic** (`finbot/analysis/diagnostic.py`)

Le diagnostic repose sur un **moteur de règles explicites** plutôt que sur un modèle opaque : chaque constat est traçable jusqu'à un seuil ou une tendance. Deux types de règles sont combinés :

1. **Niveau** : le ratio est comparé à des repères usuels (ex. dette nette / EBITDA > 3,5x → alerte).
2. **Tendance** : le ratio est comparé à sa propre évolution (ex. marge opérationnelle en baisse de plus de 2 points sur la période).

Les recommandations sont **conditionnelles** : par exemple, une érosion de la marge opérationnelle ne mène pas au même conseil selon que la marge brute recule aussi (problème de prix ou de coût des ventes) ou non (problème de frais de structure).

*<!-- À compléter avec tes propres mots : pourquoi ces seuils, quelles sources (cours, manuels, Damodaran…) -->*

### Analyse de portefeuille

- Rendements journaliers, annualisation sur 252 séances.
- **Risque** : volatilité, VaR et CVaR historiques à 95 %, drawdown maximal, ratio de Sortino, bêta par rapport à un indice.
- **Diversification** : nombre effectif de lignes (inverse de l'indice de Herfindahl), matrice de corrélations, **contribution de chaque actif au risque total** (wᵢ·(Σw)ᵢ / w'Σw).
- **Optimisation** : frontière efficiente de Markowitz (long-only, poids plafonné), portefeuilles à Sharpe maximal et à variance minimale (`scipy.optimize`, SLSQP).

## Limites et pistes d'amélioration

- **Seuils génériques** : les normes varient fortement selon les secteurs (une banque n'a rien de comparable à un éditeur de logiciels). → *Piste : comparer automatiquement aux concurrents du même secteur.*
- **Données Yahoo Finance** : gratuites mais non officielles, parfois incomplètes (souvent 4 ans d'historique seulement).
- **Optimisation sur le passé** : Markowitz est très sensible aux rendements historiques, qui prédisent mal le futur. → *Piste : modèle de Black-Litterman, contraintes sectorielles, données hors échantillon.*
- **Hypothèses simplificatrices** : rééquilibrage quotidien du portefeuille, VaR historique uniquement.

Feuille de route envisagée :
- [ ] Comparaison avec un panel de concurrents
- [ ] Module de valorisation DCF avec analyse de sensibilité
- [ ] Tableau de bord macroéconomique (BCE, Fed, inflation, courbe des taux)
- [ ] Export du rapport en PDF
- [ ] Commentaire rédigé par un LLM à partir des constats

## Structure du projet

```
app.py                     # point d'entrée Streamlit (navigation)
vues/                      # une page par module
finbot/
  data/                    # sources de données (Yahoo, fichiers, démo) -> format standard
  analysis/                # ratios, diagnostic, portefeuille (aucune dépendance à Streamlit)
  graphiques.py            # figures Plotly
  ui.py, rapport.py        # composants d'affichage et rapport Markdown
donnees_exemple/           # comptes fictifs pour tester
tests/                     # tests pytest
```

## Avertissement

Projet pédagogique réalisé dans le cadre de mon parcours académique. Les analyses produites ne constituent pas un conseil en investissement.

Développé avec l'assistance de Claude Code.
