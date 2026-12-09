# WALLET – Gestion de portefeuille numérique

**Projet de fin de formation Python – QAVAA INNOVATE**  
**Formateur :** Arnaud ADJIMON F.

## Fonctionnalités

- Inscription et connexion sécurisées avec JWT.
- Création et gestion des comptes courants et épargne.
- Dépôts, retraits et virements.
- Gestion multidevise (EUR et XOF) avec conversion automatique.
- Récupération des taux de change via une API avec fichiers JSON de secours.
- Consultation de l'historique des transactions.
- Génération de relevés de compte au format HTML.
- Journalisation des transactions et des erreurs.
- Gestion des plafonds journaliers de retrait.
- Contrôle des soldes minimums.
- Protection des comptes selon l'utilisateur connecté.

## Technologies utilisées

Python 3.12, 
FastAPI, 
SQLite, 
Pydantic, 
Jinja2, 
JWT, 
bcrypt, 
requests, 
pytest 
Uvicorn.

## Installation

**1. Cloner le dépôt**

```bash
git clone https://github.com/Olatundji7/wallet_proj.git
cd wallet_proj
```

**2. Créer et activer l'environnement virtuel**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**3. Installer les dépendances**

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

**4. Configurer les variables d'environnement**

```bash
cp .env.sample .env
```

Renseigner les paramètres dans le fichier `.env` :

```env
# Sécurité et authentification
SECRET_KEY="your_secret_key_here"
ALGORITHM="HS256"

# Paramètres des comptes
OVERDRAFT_LIMIT=100.0
INTEREST_RATE=1.5

# API de taux de change
EXCHANGE_RATE_URL="https://open.er-api.com/v6/latest"

# Limites de retrait en EUR
DAILY_WITHDRAWAL_LIMIT_EUR=10000
MINIMUM_BALANCE_EUR=1000

# Limites de retrait en XOF
DAILY_WITHDRAWAL_LIMIT_XOF=2000000
MINIMUM_BALANCE_XOF=100000
```

Remplacer la clé secrète par une valeur personnelle. Ne jamais publier le fichier `.env` sur GitHub.

## Lancement de l'application

```bash
uvicorn main:app --reload
```

**Application :** http://127.0.0.1:8000

**Documentation interactive Swagger :** http://127.0.0.1:8000/docs

## Exécution des tests

Pour lancer tous les tests automatisés :

```bash
pytest -v
```

Les tests couvrent les opérations sur les comptes, les virements multidevises, les taux de change, les plafonds de retrait, les soldes minimums et les routes de l'API.

## Journalisation

- `logs/transactions.log` : enregistrement des opérations financières.
- `logs/errors.log` : enregistrement des erreurs et opérations refusées.

## Dépôt GitHub

[https://github.com/Olatundji7/wallet_proj](https://github.com/Olatundji7/wallet_proj)


## Types de comptes disponibles

Lors de la création d'un compte, le champ `account_type` doit contenir l'une des deux valeurs suivantes :

| Type de compte | Valeur à renseigner |
|---|---|
| Compte courant | `checking` |
| Compte épargne | `savings` |

**Exemple de création d'un compte courant :**

```json
{
  "account_type": "checking",
  "balance": 100000,
  "currency": "XOF"
}
```

**Exemple de création d'un compte épargne :**

```json
{
  "account_type": "savings",
  "balance": 100000,
  "currency": "XOF"
}
```