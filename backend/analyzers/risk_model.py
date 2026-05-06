import joblib
import numpy as np
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "risk_model.pkl")


class RiskClassifier:
    def __init__(self):
        self.model = None
        if os.path.exists(MODEL_PATH):
            self.model = joblib.load(MODEL_PATH)

    def train(self, X, y):
        import xgboost as xgb
        self.model = xgb.XGBClassifier(n_estimators=100, max_depth=5, learning_rate=0.1)
        self.model.fit(X, y)
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        joblib.dump(self.model, MODEL_PATH)

    def predict_risk(self, features: dict) -> dict:
        if self.model is None:
            return {"risk_score": 0.5, "confidence": 0.0}
        X = np.array([[features.get(k, 0) for k in [
            "lines_changed", "files_changed", "complexity_delta",
            "author_exp_days", "time_of_day_hour", "has_test"
        ]]])
        proba = self.model.predict_proba(X)[0]
        return {"risk_score": float(proba[1]), "confidence": float(max(proba))}


risk_classifier = RiskClassifier()
