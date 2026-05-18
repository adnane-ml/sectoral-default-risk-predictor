# Sectoral Default Risk Predictor

> Personal ML Engineering project — Predicting corporate loan delinquency rates
> using official macroeconomic indicators from the US Federal Reserve (FRED API)

![Python](https://img.shields.io/badge/python-3.11-blue)
![XGBoost](https://img.shields.io/badge/model-XGBoost-orange)
![FastAPI](https://img.shields.io/badge/api-FastAPI-green)
![Docker](https://img.shields.io/badge/deploy-Docker-blue)
![Status](https://img.shields.io/badge/status-completed-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

---

⚠️ **Personal learning project. Hypothetical business case. See [disclaimer](docs/specifications/).**

---

## 🎯 Overview / Aperçu

**EN** — Machine learning system that predicts corporate loan delinquency rates
12 months ahead, using 20 official macroeconomic series from FRED (Federal Reserve).
Deployed as a REST API with Docker.

**FR** — Système de machine learning qui prédit les taux de défaut sur crédits
aux entreprises à 12 mois, à partir de 20 séries macro-économiques officielles
de la FRED (Réserve Fédérale). Déployé comme API REST avec Docker.

---

## 📊 Results

| Metric | Target | Achieved | Status |
|--------|--------|----------|--------|
| MAPE | < 25% | **7.27%** | ✅ Exceeded |
| MAE | < 0.5 pp | **0.094 pp** | ✅ Exceeded |
| RMSE | < 2.0 pp | **0.114 pp** | ✅ Exceeded |
| API latency | < 500 ms | **< 100 ms** | ✅ Exceeded |

---

## 🏗️ Architecture
FRED API (20 series)
│
▼
ETL Pipeline (pandas + parquet)
│
▼
Feature Engineering (304 features)

Lags: t-1, t-3, t-6, t-12
Rolling stats: 3/6/12 months
Differences + pct_change
Cyclical seasonality
│
▼
XGBoost Model (train 2010-2022, test 2023-2025)
│
▼
FastAPI REST API ── Docker



---

## 🚀 Quick start

### Prerequisites

- Python 3.11+
- Docker & docker-compose
- FRED API key (free at [fred.stlouisfed.org](https://fredaccount.stlouisfed.org/login/secure/))

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/sectoral-default-risk-predictor.git
cd sectoral-default-risk-predictor

# 2. Create virtual environment
python -m venv venv
source venv/Scripts/activate  # Windows Git Bash
# source venv/bin/activate    # Linux/Mac

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and add your FRED_API_KEY
```

### Download data & run notebooks

```bash
# Download 20 FRED series
python scripts/download_fred_data.py

# Then run notebooks in order:
# notebooks/01_eda_fred_series.ipynb
# notebooks/02_feature_engineering.ipynb
# notebooks/03_modeling.ipynb
```

### Start the API

```bash
# Option 1 — Local
uvicorn api.main:app --reload --port 8000

# Option 2 — Docker
docker-compose up
```

API available at: **http://localhost:8000**
Swagger docs at: **http://localhost:8000/docs**

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Service health check |
| `/model/info` | GET | Model metadata and metrics |
| `/predict` | POST | Predict default rate in 12 months |

### Example

```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "gdp": 25000,
    "inflation": 3.2,
    "unemployment": 4.1,
    "fed_funds_rate": 5.25,
    "vix": 18.5,
    "yield_spread": -0.3,
    "current_default_rate": 1.45
  }'
```

**Response:**
```json
{
  "predicted_default_rate_12m": 1.231,
  "current_default_rate": 1.45,
  "predicted_change": -0.219,
  "direction": "DOWN",
  "timestamp": "2026-05-18T14:48:09.797723"
}
```

---

## 📁 Project structure

sectoral-default-risk-predictor/
├── api/
│   └── main.py                    # FastAPI application
├── data/
│   ├── raw/fred/                  # 20 FRED series (parquet)
│   └── processed/                 # ML-ready dataset (178 x 304)
├── docs/
│   └── specifications/            # Project specs FR + EN
├── models/
│   ├── xgb_model.joblib           # Trained XGBoost model
│   ├── imputer.joblib             # Sklearn imputer
│   └── feature_names.txt          # 304 feature names
├── notebooks/
│   ├── 01_eda_fred_series.ipynb   # EDA — 20 FRED series
│   ├── 02_feature_engineering.ipynb # 304 features pipeline
│   └── 03_modeling.ipynb          # Baseline vs XGBoost
├── scripts/
│   └── download_fred_data.py      # FRED ETL script
├── src/
│   ├── config/settings.py         # Pydantic settings
│   ├── data/fred_client.py        # FRED API client
│   ├── data/fred_catalog.py       # 20 series catalog
│   ├── features/temporal_features.py # Feature engineering
│   └── utils/logger.py            # Loguru logger
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md

---

## 🛠️ Tech stack

| Category | Technology |
|----------|------------|
| Language | Python 3.11 |
| ML | XGBoost, scikit-learn |
| Data | pandas, numpy, pyarrow |
| API | FastAPI, Pydantic v2, Uvicorn |
| Deployment | Docker, docker-compose |
| Logging | loguru |
| Config | pydantic-settings |

---

## 📚 Documentation

- 🇫🇷 [Cahier des charges](docs/specifications/Cahier_Des_Charges_FR.docx)
- 🇬🇧 [Project Specifications](docs/specifications/Project_Specifications_EN.docx)

---

## 👤 Author

Software engineer with a background in backend development
(Python, Java, C++), currently building ML Engineering expertise
through end-to-end projects on real-world financial data.
Open to Data Engineer, AI Backend, and MLOps roles

---

## 📄 License

MIT License