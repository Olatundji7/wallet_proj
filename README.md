# WALLET – Gestion de portefeuille numérique

**Projet de fin de formation Python – QAVAA INNOVATE**  
**Formateur :** Arnaud ADJIMON F.

## Fonctionnalités

- Inscription et connexion sécurisées avec JWT.
- Création et gestion des comptes courants et épargne.
- Dépôts, retraits et virements.
- Gestion multidevise (EUR et XOF) avec conversion automatique.
- Récupération des taux de change via une API avec fichiers de secours.
- Consultation de l'historique des transactions.
- Génération de relevés de compte au format HTML.
- Journalisation des transactions et des erreurs.
- Contrôle des plafonds journaliers de retrait et des soldes minimums.
- Protection des comptes selon l'utilisateur connecté.

## Technologies

Python 3.12, FastAPI, SQLite, Pydantic, Jinja2, JWT, bcrypt, requests, pytest.

## Installation

**1. Cloner le projet**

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

**4. Configurer l'environnement**

```bash
cp .env.sample .env
```

Renseigner les paramètres dans `.env` :

```env
SECRET_KEY="votre_cle_secrete"
ALGORITHM="HS256"

OVERDRAFT_LIMIT=100.0
INTEREST_RATE=1.5

EXCHANGE_RATE_URL="https://open.er-api.com/v6/latest"

DAILY_WITHDRAWAL_LIMIT_EUR=10000
MINIMUM_BALANCE_EUR=1000

DAILY_WITHDRAWAL_LIMIT_XOF=2000000
MINIMUM_BALANCE_XOF=100000
```

## Lancement de l'application

```bash
uvicorn main:app --reload
```

- Application : http://127.0.0.1:8000
- Documentation Swagger : http://127.0.0.1:8000/docs

## Exécution des tests

```bash
pytest -v
```

Les tests vérifient les opérations sur les comptes, les virements multidevises, les taux de change, les plafonds de retrait, les soldes minimums et les routes de l'API.

## Journalisation

- `logs/transactions.log` : historique des opérations.
- `logs/errors.log` : erreurs et opérations refusées.