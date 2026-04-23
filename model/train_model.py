"""
Loan Detection System - XGBoost Model Training
Generates synthetic loan data and trains a tuned XGBoost classifier.
Run: python model/train_model.py
"""

import numpy as np
import pandas as pd
import os
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, classification_report, confusion_matrix
)
from xgboost import XGBClassifier

# ──────────────────────────────────────────────
# 1. Synthetic Dataset Generation
# ──────────────────────────────────────────────

def generate_loan_dataset(n_samples: int = 6000, random_state: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(random_state)

    gender            = rng.choice([0, 1], size=n_samples, p=[0.25, 0.75])          # 0=Female, 1=Male
    married           = rng.choice([0, 1], size=n_samples, p=[0.40, 0.60])
    dependents        = rng.choice([0, 1, 2, 3], size=n_samples, p=[0.52, 0.22, 0.16, 0.10])
    education         = rng.choice([0, 1], size=n_samples, p=[0.20, 0.80])          # 0=Not Graduate, 1=Graduate
    self_employed     = rng.choice([0, 1], size=n_samples, p=[0.82, 0.18])
    property_area     = rng.choice([0, 1, 2], size=n_samples, p=[0.30, 0.38, 0.32])  # 0=Rural,1=SemiUrban,2=Urban
    credit_history    = rng.choice([0, 1], size=n_samples, p=[0.15, 0.85])

    # Income with realistic log-normal distribution
    applicant_income   = np.round(rng.lognormal(mean=8.8, sigma=0.6, size=n_samples)).astype(int)
    applicant_income   = np.clip(applicant_income, 1500, 120000)
    coapplicant_income = np.where(
        married == 1,
        np.round(rng.lognormal(mean=7.5, sigma=0.8, size=n_samples)).astype(int),
        np.zeros(n_samples, dtype=int)
    )
    coapplicant_income = np.clip(coapplicant_income, 0, 60000)

    loan_amount      = np.round(rng.lognormal(mean=4.9, sigma=0.5, size=n_samples)).astype(int)
    loan_amount      = np.clip(loan_amount, 10, 700)
    loan_amount_term = rng.choice([12, 36, 60, 84, 120, 180, 240, 300, 360, 480],
                                   size=n_samples, p=[0.02, 0.03, 0.04, 0.04, 0.05, 0.07, 0.07, 0.08, 0.55, 0.05])

    # ── Engineered features ──
    total_income    = applicant_income + coapplicant_income
    emi             = (loan_amount * 1000) / loan_amount_term
    balance_income  = total_income - emi

    # ── Label generation (logistic probability) ──
    log_score = (
          0.9 * credit_history
        + 0.5 * education
        + 0.4 * (married)
        + 0.3 * (property_area == 1).astype(int)  # semi-urban slight boost
        + 0.2 * (property_area == 2).astype(int)  # urban slight boost
        - 0.3 * (dependents >= 2).astype(int)
        - 0.4 * self_employed
        + 0.6 * np.log1p(balance_income / 1000)
        - 0.4 * np.log1p(emi / 1000)
        + rng.normal(0, 0.5, n_samples)            # noise
    )
    prob_approve  = 1 / (1 + np.exp(-log_score))
    loan_status   = (rng.random(n_samples) < prob_approve).astype(int)  # 1=Approved, 0=Rejected

    df = pd.DataFrame({
        "Gender":            gender,
        "Married":           married,
        "Dependents":        dependents,
        "Education":         education,
        "Self_Employed":     self_employed,
        "ApplicantIncome":   applicant_income,
        "CoapplicantIncome": coapplicant_income,
        "LoanAmount":        loan_amount,
        "Loan_Amount_Term":  loan_amount_term,
        "Credit_History":    credit_history,
        "Property_Area":     property_area,
        "Total_Income":      total_income,
        "EMI":               emi.round(2),
        "Balance_Income":    balance_income.round(2),
        "Loan_Status":       loan_status,
    })
    return df


# ──────────────────────────────────────────────
# 2. Train
# ──────────────────────────────────────────────

def train(save_dir: str = None):
    if save_dir is None:
        save_dir = os.path.dirname(os.path.abspath(__file__))

    print("-" * 55)
    print("  Loan Detection System - XGBoost Trainer")
    print("-" * 55)

    print("\n[1/5] Generating synthetic loan dataset ...")
    df = generate_loan_dataset(n_samples=6000, random_state=42)
    print(f"      Dataset shape : {df.shape}")
    print(f"      Approval rate : {df['Loan_Status'].mean():.1%}")

    # ── Save dataset ──
    data_dir  = os.path.join(os.path.dirname(save_dir), "data")
    os.makedirs(data_dir, exist_ok=True)
    df.to_csv(os.path.join(data_dir, "loan_data.csv"), index=False)
    print(f"      Dataset saved -> data/loan_data.csv")

    features = [
        "Gender", "Married", "Dependents", "Education", "Self_Employed",
        "ApplicantIncome", "CoapplicantIncome", "LoanAmount",
        "Loan_Amount_Term", "Credit_History", "Property_Area",
        "Total_Income", "EMI", "Balance_Income"
    ]
    X = df[features].values
    y = df["Loan_Status"].values

    print("\n[2/5] Splitting data (80 / 20) ...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    print("\n[3/5] Scaling features ...")
    scaler  = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test  = scaler.transform(X_test)

    print("\n[4/5] Training XGBoost classifier ...")
    model = XGBClassifier(
        n_estimators     = 300,
        max_depth        = 5,
        learning_rate    = 0.08,
        subsample        = 0.85,
        colsample_bytree = 0.80,
        gamma            = 0.1,
        reg_alpha        = 0.1,
        reg_lambda       = 1.5,
        min_child_weight = 3,
        scale_pos_weight = (y_train == 0).sum() / (y_train == 1).sum(),
        eval_metric      = "logloss",
        random_state     = 42,
        n_jobs           = -1,
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    print("\n[5/5] Evaluating ...")
    y_pred  = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    acc     = accuracy_score(y_test, y_pred)
    prec    = precision_score(y_test, y_pred)
    rec     = recall_score(y_test, y_pred)
    f1      = f1_score(y_test, y_pred)
    auc     = roc_auc_score(y_test, y_proba)

    print(f"\n  Accuracy  : {acc:.4f}")
    print(f"  Precision : {prec:.4f}")
    print(f"  Recall    : {rec:.4f}")
    print(f"  F1-Score  : {f1:.4f}")
    print(f"  ROC-AUC   : {auc:.4f}")
    print("\n" + classification_report(y_test, y_pred, target_names=["Rejected", "Approved"]))

    # ── Confusion matrix ──
    cm = confusion_matrix(y_test, y_pred)
    print(f"  Confusion Matrix:\n  TN={cm[0,0]}  FP={cm[0,1]}\n  FN={cm[1,0]}  TP={cm[1,1]}")

    # ── Feature importances ──
    importances = model.feature_importances_
    fi = sorted(zip(features, importances), key=lambda x: x[1], reverse=True)
    print("\n  Feature Importances (top 10):")
    for feat, imp in fi[:10]:
        bar = "#" * int(imp * 200)
        print(f"  {feat:<22} {imp:.4f}  {bar}")

    # ── Serialize ──
    os.makedirs(save_dir, exist_ok=True)
    model_path  = os.path.join(save_dir, "loan_model.pkl")
    scaler_path = os.path.join(save_dir, "scaler.pkl")
    joblib.dump(model,  model_path)
    joblib.dump(scaler, scaler_path)
    print(f"\n  Model  saved -> {model_path}")
    print(f"  Scaler saved -> {scaler_path}")
    print("\n[OK] Training complete!\n")

    return model, scaler, features, fi


if __name__ == "__main__":
    train()
