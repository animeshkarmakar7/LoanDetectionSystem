"""
Loan Detection System - Flask REST API
Serves the frontend and exposes XGBoost prediction endpoints.

Run:
    python app.py
Then open: http://localhost:5000
"""

import os
import sys
import numpy as np
import joblib
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

# ──────────────────────────────────────────────
# App Setup
# ──────────────────────────────────────────────

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR   = os.path.join(BASE_DIR, "model")
MODEL_PATH  = os.path.join(MODEL_DIR, "loan_model.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")

FEATURES = [
    "Gender", "Married", "Dependents", "Education", "Self_Employed",
    "ApplicantIncome", "CoapplicantIncome", "LoanAmount",
    "Loan_Amount_Term", "Credit_History", "Property_Area",
    "Total_Income", "EMI", "Balance_Income"
]

FEATURE_LABELS = {
    "Gender":            "Gender",
    "Married":           "Marital Status",
    "Dependents":        "Dependents",
    "Education":         "Education Level",
    "Self_Employed":     "Self Employed",
    "ApplicantIncome":   "Applicant Income",
    "CoapplicantIncome": "Co-applicant Income",
    "LoanAmount":        "Loan Amount",
    "Loan_Amount_Term":  "Loan Term",
    "Credit_History":    "Credit History",
    "Property_Area":     "Property Area",
    "Total_Income":      "Total Income",
    "EMI":               "Monthly EMI",
    "Balance_Income":    "Balance Income",
}

# ──────────────────────────────────────────────
# Model Loading
# ──────────────────────────────────────────────

model  = None
scaler = None

def load_model():
    global model, scaler
    if not os.path.exists(MODEL_PATH) or not os.path.exists(SCALER_PATH):
        print("[WARN]  Model not found. Training now ...")
        _train_model()

    model  = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    print("[OK]  Model loaded successfully.")


def _train_model():
    """Auto-train model if not present."""
    sys.path.insert(0, MODEL_DIR)
    from train_model import train
    train(save_dir=MODEL_DIR)


# ──────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status":       "ok",
        "model_loaded": model is not None,
        "features":     FEATURES,
    })


@app.route("/api/predict", methods=["POST"])
def predict():
    """
    Expects JSON:
    {
        "Gender":            0 or 1,
        "Married":           0 or 1,
        "Dependents":        0–3,
        "Education":         0 or 1,
        "Self_Employed":     0 or 1,
        "ApplicantIncome":   int,
        "CoapplicantIncome": int,
        "LoanAmount":        int (thousands),
        "Loan_Amount_Term":  int (months),
        "Credit_History":    0 or 1,
        "Property_Area":     0, 1, or 2
    }
    """
    if model is None or scaler is None:
        return jsonify({"error": "Model not loaded"}), 503

    data = request.get_json(force=True)

    # ── Parse raw inputs ──
    try:
        gender            = int(data["Gender"])
        married           = int(data["Married"])
        dependents        = int(data["Dependents"])
        education         = int(data["Education"])
        self_employed     = int(data["Self_Employed"])
        applicant_income  = float(data["ApplicantIncome"])
        coapplicant_income= float(data["CoapplicantIncome"])
        loan_amount       = float(data["LoanAmount"])
        loan_amount_term  = float(data["Loan_Amount_Term"])
        credit_history    = int(data["Credit_History"])
        property_area     = int(data["Property_Area"])
    except (KeyError, ValueError, TypeError) as e:
        return jsonify({"error": f"Invalid input: {e}"}), 400

    # ── Engineered features ──
    total_income   = applicant_income + coapplicant_income
    emi            = (loan_amount * 1000) / max(loan_amount_term, 1)
    balance_income = total_income - emi

    feature_vector = np.array([[
        gender, married, dependents, education, self_employed,
        applicant_income, coapplicant_income, loan_amount,
        loan_amount_term, credit_history, property_area,
        total_income, round(emi, 2), round(balance_income, 2)
    ]])

    # ── Scale & Predict ──
    feature_vector_scaled = scaler.transform(feature_vector)
    prediction  = int(model.predict(feature_vector_scaled)[0])
    probability = float(model.predict_proba(feature_vector_scaled)[0][1])

    # ── Risk analysis ──
    risk_factors = []
    if credit_history == 0:
        risk_factors.append("Poor credit history is the biggest risk factor")
    if emi > total_income * 0.5:
        risk_factors.append("EMI exceeds 50% of total income")
    if dependents >= 3:
        risk_factors.append("High number of dependents increases financial burden")
    if self_employed == 1 and applicant_income < 5000:
        risk_factors.append("Low income for self-employed applicant")
    if loan_amount > 300 and total_income < 8000:
        risk_factors.append("Loan amount is high relative to income")

    positive_factors = []
    if credit_history == 1:
        positive_factors.append("Good credit history")
    if total_income > 10000:
        positive_factors.append("Strong combined income")
    if education == 1:
        positive_factors.append("Graduate education level")
    if property_area == 1:
        positive_factors.append("Semi-urban property area (favorable)")
    if balance_income > 3000:
        positive_factors.append("Healthy balance income after EMI")

    return jsonify({
        "prediction":       prediction,
        "approved":         bool(prediction == 1),
        "probability":      round(probability * 100, 2),
        "rejection_prob":   round((1 - probability) * 100, 2),
        "risk_factors":     risk_factors,
        "positive_factors": positive_factors,
        "computed": {
            "total_income":   round(total_income, 2),
            "monthly_emi":    round(emi, 2),
            "balance_income": round(balance_income, 2),
        }
    })


@app.route("/api/feature-importance", methods=["GET"])
def feature_importance():
    """Returns feature importances for visualization."""
    if model is None:
        return jsonify({"error": "Model not loaded"}), 503

    importances = model.feature_importances_.tolist()
    total = sum(importances)
    result = []
    for feat, imp in zip(FEATURES, importances):
        result.append({
            "feature":    feat,
            "label":      FEATURE_LABELS.get(feat, feat),
            "importance": round(imp / total * 100, 2),
            "raw":        round(imp, 6),
        })

    result.sort(key=lambda x: x["importance"], reverse=True)
    return jsonify({"features": result})


@app.route("/api/retrain", methods=["POST"])
def retrain():
    """Retrain the model (admin utility)."""
    try:
        _train_model()
        load_model()
        return jsonify({"status": "retrained", "message": "Model retrained successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ──────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────

if __name__ == "__main__":
    load_model()
    print("\n[*] Loan Detection API running at http://localhost:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
