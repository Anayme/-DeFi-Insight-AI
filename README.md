
# DeFi Insight AI

Application intelligente d'analyse des marchés de la finance décentralisée (DeFi).

## Présentation du projet

DeFi Insight AI est une application développée dans le cadre du module Développement des Applications Intelligentes à l'EMSI Marrakech.

Elle centralise les données financières et blockchain afin de faciliter l'analyse des marchés, la prédiction des prix, la détection des anomalies et la surveillance des risques.

## Problématique

Les marchés DeFi sont volatils et génèrent une grande quantité de données provenant de différentes plateformes.

Notre objectif est de proposer une application centralisée permettant de collecter, analyser et visualiser ces données grâce au Machine Learning et à l'automatisation.

## Fonctionnalités principales

- Suivi des prix et volumes de six cryptomonnaies.
- Analyse du pool Uniswap V3 WETH/USDC.
- Calcul des indicateurs techniques RSI, MACD et moyennes mobiles.
- Prédiction journalière avec Random Forest.
- Détection des anomalies avec Isolation Forest.
- Évaluation du risque et génération de signaux BUY, SELL et WAIT.
- Analyse on-chain de quatre réseaux blockchain.
- Alertes personnalisées.
- Automatisation des traitements avec n8n.
- Sauvegarde locale des données.

## Architecture

```mermaid
flowchart TD
    A[CoinGecko] --> D[Collecte des données]
    B[Uniswap via GeckoTerminal] --> D
    C[growthepie] --> D
    D --> E[Stockage CSV et JSON]
    E --> F[Prétraitement Python]
    F --> G[Random Forest]
    F --> H[Isolation Forest]
    F --> I[Indicateurs techniques]
    G --> J[PostgreSQL]
    H --> J
    I --> J
    J --> K[FastAPI]
    K --> L[Streamlit]
    M[n8n] --> K
```

## Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python 3.12 | Collecte et traitement des données |
| FastAPI | Backend et API REST |
| Streamlit | Interface utilisateur |
| PostgreSQL | Stockage des données |
| Docker Compose | Exécution de PostgreSQL et n8n |
| n8n | Automatisation et alertes |
| Scikit-learn | Machine Learning |
| Pandas et NumPy | Prétraitement |
| Plotly | Visualisation interactive |
| Git et GitHub | Gestion du code source |

## Sources de données

Les chiffres suivants correspondent à l'expérimentation du 14 décembre 2026.

| Source | Observations | Utilisation |
|---|---:|---|
| CoinGecko | 2274 | Prix et volumes de six tokens |
| Uniswap V3 via GeckoTerminal | 179 | Données OHLCV journalières |
| growthepie | 5310 | Indicateurs blockchain après nettoyage |

### Tokens suivis

ETH, UNI, AAVE, LINK, CRV et COMP.

### Réseaux blockchain analysés

Ethereum, Arbitrum, Base et Optimism.

Les données sont sauvegardées localement au format CSV et JSON afin de limiter la dépendance aux API externes.

## Machine Learning

### Prédiction journalière

Le modèle Random Forest estime le rendement du lendemain afin de reconstruire le prix de clôture du pool WETH/USDC.

Le modèle utilise 12 variables explicatives.

La séparation chronologique des données est effectuée comme suit :

- Entraînement : 114 observations.
- Validation : 25 observations.
- Test : 25 observations.

Le modèle est comparé à une baseline naïve qui utilise le dernier prix connu comme prévision.

### Résultats expérimentaux

| Métrique | Random Forest | Baseline naïve |
|---|---:|---:|
| MAE | 40.84 USD | 40.42 USD |
| RMSE | 59.95 USD | 62.63 USD |
| MAPE | 2.69 % | 2.67 % |
| R² | 0.7567 | 0.7345 |
| Direction Accuracy | 56 % | 0 % |

La baseline ne prédit aucune variation de prix, ce qui explique son score directionnel.

La baseline obtient une meilleure MAE, tandis que Random Forest présente une meilleure RMSE. La baseline a été retenue comme prévision de référence sur la validation.

Ces résultats restent expérimentaux.

### Détection des anomalies

Isolation Forest est utilisé pour identifier les comportements inhabituels du marché.

- Observations analysées : 165.
- Anomalies détectées : 21.
- Taux global d'anomalies : 12.73 %.
- Anomalies dans le jeu de test : 15 sur 50.

Une anomalie ne correspond pas nécessairement à une fraude.

## Automatisation avec n8n

Trois workflows sont disponibles dans le dossier workflows/ :

1. daily_data_refresh.json : collecte des données, prétraitement, entraînement et mise à jour de la base.
2. market_risk_monitoring.json : surveillance des risques et des anomalies.
3. personalized_alerts.json : évaluation des seuils personnalisés et génération de notifications.

## Structure du projet

```text
DeFi-Insight-AI/
├── backend/
├── frontend/
├── data/
│   ├── raw/
│   └── processed/
├── ml/
│   └── saved_models/
├── notebooks/
├── reports/
├── scripts/
├── tests/
├── workflows/
├── .streamlit/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── requirements-lock.txt
└── README.md
```

## Installation

### Prérequis

- Python 3.12
- Git
- Docker Desktop
- Docker Compose
- Une clé CoinGecko Demo pour l'actualisation des données

### Création de l'environnement virtuel

Sous Windows PowerShell :

```powershell
py -3.12 -m venv defi_env
.\defi_env\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
```

### Configuration

Créer le fichier .env depuis le fichier d'exemple :

```powershell
Copy-Item .env.example .env
```

Renseigner la clé API et remplacer le mot de passe PostgreSQL dans le fichier .env. Le mot de passe doit correspondre à celui utilisé dans DATABASE_URL.

### Démarrer les services Docker

```powershell
docker compose up -d
docker compose ps
```

### Initialiser la base de données

```powershell
python .\scripts\init_database.py
```

### Démarrer le backend FastAPI

Dans un premier terminal :

```powershell
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Le backend est accessible sur http://localhost:8000.

La documentation Swagger est accessible sur http://localhost:8000/docs.

Le backend est lié à toutes les interfaces pour permettre à n8n, exécuté dans Docker, de communiquer avec lui. Cette configuration est destinée à un environnement local de démonstration.

### Démarrer le frontend Streamlit

Dans un deuxième terminal, avec l'environnement virtuel activé :

```powershell
python -m streamlit run .\frontend\app.py --server.port 8501
```

L'application est accessible sur http://localhost:8501.

### Configurer n8n

Ouvrir http://localhost:5678.

Importer les trois fichiers JSON disponibles dans le dossier workflows/.

Les requêtes HTTP des workflows communiquent avec FastAPI via :

http://host.docker.internal:8000

Vérifier les paramètres des workflows et les activer si nécessaire.

## Actualisation et entraînement des modèles

Pour relancer manuellement la chaîne de traitement :

```powershell
python .\scripts\collect_coingecko.py
python .\scripts\collect_uniswap.py
python .\scripts\collect_growthepie.py
python .\scripts\preprocessing.py
python .\ml\train_prediction.py
python .\ml\train_anomaly.py
python .\ml\predict.py
python .\ml\evaluate_models.py
python .\scripts\init_database.py
```

Les collectes nécessitent une connexion Internet et des API disponibles.

## Tests

Après le démarrage du backend :

```powershell
python .\tests\test_api_endpoints.py
```

Résultats de l'expérimentation initiale :

- Nombre d'endpoints testés : 19.
- Tests réussis : 19.
- Tests échoués : 0.

Les alertes personnalisées et leur enregistrement dans PostgreSQL ont également été testés.

## Limites

- Historique relativement court pour l'entraînement.
- Jeu de test limité à 25 jours pour la prédiction.
- Random Forest ne dépasse pas la baseline en MAE.
- Les indicateurs on-chain ne sont pas encore intégrés au modèle prédictif.
- Dépendance aux API externes pour l'actualisation.
- Les signaux produits ne garantissent aucun rendement.

## Perspectives

- Collecter davantage de données historiques.
- Tester d'autres modèles de séries temporelles.
- Intégrer les indicateurs on-chain aux variables explicatives.
- Étendre l'analyse à plusieurs pools de liquidité.
- Améliorer l'évaluation avec une validation temporelle plus étendue.

## Membres du groupe

- Aymane Ikram
- Ali Taquahout
- Fatimaezzahra Chelligui

EMSI Marrakech — 5ème année IA & Data

Année universitaire 2026-2027

## Avertissement

Ce projet est réalisé dans un cadre académique.

Les prédictions et signaux sont destinés à l'analyse expérimentale et ne constituent pas des recommandations financières personnalisées.
