# 🏦 LoanSense AI — Loan Detection System

An AI-powered loan eligibility prediction system using **XGBoost**, served by a **Flask** REST API with a stunning dark glassmorphism web UI.

---

## 📁 Project Structure

```
LoanDetectionSystem/
├── app.py                   # Flask REST API + frontend server
├── requirements.txt         # Python dependencies
├── model/
│   ├── train_model.py       # XGBoost training script
│   ├── loan_model.pkl       # Trained model (auto-generated)
│   └── scaler.pkl           # Feature scaler (auto-generated)
├── data/
│   └── loan_data.csv        # Synthetic training dataset (auto-generated)
├── templates/
│   └── index.html           # Main web UI
└── static/
    ├── style.css            # Dark glassmorphism styles
    └── script.js            # Frontend logic
```

---

## ⚡ Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
python app.py
```
> The model will **auto-train** on first run if `loan_model.pkl` doesn't exist.

### 3. Open in Browser
```
http://localhost:5000
```

---

## 🎯 Input Features

| Feature | Description | Values |
|---|---|---|
| Gender | Applicant's gender | Male / Female |
| Married | Marital status | Yes / No |
| Dependents | Number of dependents | 0 / 1 / 2 / 3+ |
| Education | Education level | Graduate / Not Graduate |
| Self_Employed | Employment type | Yes / No |
| ApplicantIncome | Monthly income (₹) | 1,000+ |
| CoapplicantIncome | Co-applicant monthly income (₹) | 0+ |
| LoanAmount | Requested loan amount (₹ thousands) | 10 – 700 |
| Loan_Amount_Term | Loan repayment term (months) | 12 – 360 |
| Credit_History | Credit track record | Good / Poor |
| Property_Area | Property location | Rural / Semi-Urban / Urban |

### Engineered Features (auto-computed)
- **Total Income** = ApplicantIncome + CoapplicantIncome
- **EMI** = (LoanAmount × 1000) / Loan_Amount_Term
- **Balance Income** = Total Income − EMI

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Load web UI |
| GET | `/api/health` | Server & model status |
| POST | `/api/predict` | Predict loan eligibility |
| GET | `/api/feature-importance` | Model feature weights |
| POST | `/api/retrain` | Retrain model |

### Example Prediction Request
```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "Gender": 1, "Married": 1, "Dependents": 0,
    "Education": 1, "Self_Employed": 0,
    "ApplicantIncome": 60000, "CoapplicantIncome": 20000,
    "LoanAmount": 150, "Loan_Amount_Term": 360,
    "Credit_History": 1, "Property_Area": 1
  }'
```

### Response
```json
{
  "approved": true,
  "prediction": 1,
  "probability": 92.4,
  "rejection_prob": 7.6,
  "positive_factors": ["Good credit history", "Strong combined income"],
  "risk_factors": [],
  "computed": {
    "total_income": 80000,
    "monthly_emi": 416.67,
    "balance_income": 79583.33
  }
}
```

---

## 🤖 Model Details

- **Algorithm**: XGBoost Classifier
- **Training Samples**: 6,000 synthetic records
- **Train / Test Split**: 80% / 20%
- **Hyperparameters**: n_estimators=300, max_depth=5, learning_rate=0.08
- **Expected Accuracy**: ≥ 82%
- **Expected ROC-AUC**: ≥ 0.88

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| Flask | 3.0.3 | REST API server |
| flask-cors | 4.0.1 | CORS headers |
| xgboost | 2.0.3 | ML classifier |
| scikit-learn | 1.4.2 | Preprocessing, metrics |
| pandas | 2.2.2 | Data manipulation |
| numpy | 1.26.4 | Numerical ops |
| joblib | 1.4.2 | Model serialization |
