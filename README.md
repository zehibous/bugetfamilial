# Budget Familial — Application de bureau

Application de bureau pour la gestion du budget familial : comptes, transactions,
catégories, budgets mensuels, objectifs d'épargne et rapports.

## Lancer en mode développement

```bat
cd budget_app
python main.py
```

## Lancer l'exécutable

Un exécutable Windows est disponible dans `dist/BudgetFamilial/BudgetFamilial.exe`.

## Fonctionnalités

- **Tableau de bord** : solde total, revenus/dépenses du mois, graphiques.
- **Transactions** : ajout, modification, suppression, filtres, recherche.
- **Comptes** : comptes courant, épargne, espèces, cartes de crédit, investissement.
- **Catégories** : revenus et dépenses, personnalisables (couleur, icône).
- **Budgets** : budgets mensuels par catégorie avec barres de progression.
- **Objectifs** : objectifs d'épargne avec suivi de progression.
- **Rapports** : évolution mensuelle, top dépenses, export CSV.
- **Paramètres** : thème clair/sombre, sauvegarde/restauration, réinitialisation.

## Données

Les données sont stockées localement dans une base SQLite :
`%LOCALAPPDATA%\BudgetFamilial\budget.db`

## Stack

Python 3, CustomTkinter, Matplotlib, SQLite. Packaging via PyInstaller.
"""