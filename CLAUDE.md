# CLAUDE.md : consignes pour Claude Code

## Contexte
Projet étudiant : **FinBot Analyse**, une application Streamlit d'analyse financière (entreprise cotée, comptes importés, portefeuille) qui produit ratios, graphiques et axes d'amélioration. Le dépôt sert à **valoriser un dossier académique** : la clarté du code et la justesse financière comptent plus que le nombre de fonctionnalités.

## Mon profil (à adapter)
- Étudiant, je découvre encore Python et la finance de marché / d'entreprise.
- **Explique chaque choix** (financier et technique) en quelques phrases avant ou après le code.
- Quand une notion financière apparaît (WACC, VaR, DuPont…), donne la définition et la formule.
- Je dois pouvoir défendre tout le code devant un jury : privilégie le simple et lisible au « malin ».

## Commandes
- Lancer l'appli : `streamlit run app.py`
- Tests : `pytest`
- Installer : `pip install -r requirements.txt`

## Architecture
- `finbot/data/` : toute source de données est convertie au **format standard** défini dans `finbot/data/schema.py` (DataFrame : postes en index, années en colonnes, montants en millions).
- `finbot/analysis/` : calculs purs, **aucun import de Streamlit** (pour rester testable).
- `finbot/graphiques.py` : toutes les figures Plotly.
- `vues/` : pages Streamlit, minces, qui appellent `finbot/`.
- Le diagnostic est un **moteur de règles explicites** (`diagnostic.py`) : chaque constat a un niveau (`point_fort` / `vigilance` / `alerte`), une explication chiffrée et une recommandation. Ne pas le remplacer par une boîte noire.

## Conventions
- Code, noms de variables et textes de l'interface **en français**.
- Fonctions courtes, docstring pour chaque fonction publique.
- Un ratio manquant doit donner `NaN`, jamais faire planter l'analyse.
- Graphiques : une seule échelle verticale par graphique (pas de double axe), palette `SERIES` dans l'ordre, couleurs `ETAT` réservées aux constats.
- Toute nouvelle fonction de calcul a **un test** dans `tests/` avec une valeur vérifiable à la main.
- Après chaque modification : lancer `pytest` et vérifier que l'appli démarre.

## Méthode de travail
1. Pour toute nouvelle fonctionnalité : **proposer un plan d'abord**, sans coder, et attendre ma validation.
2. Avancer par petites étapes ; à chaque étape fonctionnelle, proposer un message de commit clair.
3. Signaler les limites méthodologiques de ce qu'on ajoute (biais, hypothèses), pour la section « Limites » du README.

## Feuille de route
- [ ] Comparaison avec des concurrents (panel de tickers du même secteur)
- [ ] Module DCF (projections, WACC, valeur terminale, tableau de sensibilité)
- [ ] Tableau de bord macro (API BCE, FRED)
- [ ] Export PDF du rapport
- [ ] Déploiement sur Streamlit Community Cloud
