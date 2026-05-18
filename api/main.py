"""
Sectoral Default Risk Predictor — REST API
"""
from pathlib import Path
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# ── Setup ──────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR   = PROJECT_ROOT / "models"

app = FastAPI(
    title="Sectoral Default Risk Predictor",
    description="Predicts sectoral NPL rates using macroeconomic indicators",
    version="1.0.0",
)

# ── Charger le modele au demarrage ─────────────────────
try:
    model         = joblib.load(MODELS_DIR / "xgb_model.joblib")
    imputer       = joblib.load(MODELS_DIR / "imputer.joblib")
    feature_names = (MODELS_DIR / "feature_names.txt").read_text().splitlines()
    print(f"✅ Model loaded | {len(feature_names)} features")
except Exception as e:
    print(f"⚠️ Model not loaded: {e}")
    model = imputer = feature_names = None


# ── Schemas ────────────────────────────────────────────
class PredictionRequest(BaseModel):
    gdp:                    float
    inflation:              float
    unemployment:           float
    fed_funds_rate:         float
    vix:                    float
    yield_spread:           float
    current_default_rate:   float

class PredictionResponse(BaseModel):
    predicted_default_rate_12m: float
    current_default_rate:       float
    predicted_change:           float
    direction:                  str
    timestamp:                  str


# ── Endpoints ──────────────────────────────────────────
@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": model is not None,
        "n_features": len(feature_names) if feature_names else 0,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/model/info")
def model_info():
    return {
        "model_type":      "XGBoost",
        "target":          "DRBLACBS — Delinquency Rate, Business Loans",
        "horizon":         "12 months",
        "n_features":      len(feature_names) if feature_names else 0,
        "metrics": {
            "mae":                0.0936,
            "rmse":               0.1143,
            "mape_pct":           7.27,
            "direction_accuracy": 47.6,
        },
        "training_period": "2010-2022",
        "test_period":     "2023-2025",
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(req: PredictionRequest):
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    # Construire le vecteur de features
    input_dict = {feat: np.nan for feat in feature_names}

    # Remplir les features connues
    for feat, val in {
        "GDP":            req.gdp,
        "CPIAUCSL":       req.inflation,
        "UNRATE":         req.unemployment,
        "FEDFUNDS":       req.fed_funds_rate,
        "VIXCLS":         req.vix,
        "T10Y2Y":         req.yield_spread,
        "DRBLACBS":       req.current_default_rate,
        "DRBLACBS_lag1":  req.current_default_rate,
    }.items():
        if feat in input_dict:
            input_dict[feat] = val

    # Imputer + predict
    X = pd.DataFrame([input_dict])
    X_clean = pd.DataFrame(
        imputer.transform(X),
        columns=feature_names,
    )
    prediction = float(model.predict(X_clean)[0])
    change     = round(prediction - req.current_default_rate, 4)
    direction  = "UP" if change > 0.001 else "DOWN" if change < -0.001 else "STABLE"

    return PredictionResponse(
        predicted_default_rate_12m = round(prediction, 4),
        current_default_rate       = req.current_default_rate,
        predicted_change           = change,
        direction                  = direction,
        timestamp                  = datetime.now().isoformat(),
    )