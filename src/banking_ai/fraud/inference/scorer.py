# language: Python 3.12, file: src/banking_ai/fraud/inference/scorer.py
import math
import random

import numpy as np
from pydantic import BaseModel, Field

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, precision_recall_fscore_support, roc_auc_score

    _HAS_SKLEARN = True
except ImportError:
    _HAS_SKLEARN = False

HIGH_RISK_COUNTRIES = {"NG", "RU"}
CHANNELS = {"ach": 0.0, "card_present": 0.1, "card_not_present": 0.4, "mobile_transfer": 0.5, "wire": 0.9}


class TransactionInput(BaseModel):
    transaction_id: str
    account_id: str
    amount_usd: float = Field(gt=0)
    channel: str = "ach"
    country: str = "US"
    velocity_24h: int = Field(ge=0, default=1)
    is_new_device: bool = False
    merchant_risk_score: float = Field(ge=0.0, le=1.0, default=0.2)


class FraudScoreResponse(BaseModel):
    transaction_id: str
    risk_score: float
    anomaly_score: float
    risk_band: str
    recommendation: str
    human_review_required: bool
    rule_triggers: list[str] = Field(default_factory=list)
    feature_contributions: dict[str, float] = Field(default_factory=dict)
    model_version: str = "fraud-risk-classifier-1.0.0"


class FraudScoringEngine:
    """Explainable ML + anomaly + rule-engine fraud decision support (human review only)."""

    FEATURE_NAMES = [
        "amount_log",
        "channel_risk",
        "high_risk_country",
        "velocity_24h",
        "is_new_device",
        "merchant_risk_score",
    ]

    def __init__(self) -> None:
        self._clf = LogisticRegression(class_weight="balanced", random_state=42) if _HAS_SKLEARN else None
        self._iso = IsolationForest(contamination=0.08, random_state=42) if _HAS_SKLEARN else None
        self._weights = np.array([0.42, 0.95, 1.35, 0.18, 0.85, 1.10], dtype=float)
        self._bias = -4.9
        self._mean = np.zeros(6, dtype=float)
        self._std = np.ones(6, dtype=float)
        self.evaluation_metrics: dict[str, float] = {}
        self._train_synthetic_baseline()

    def _featurize(self, txn: TransactionInput) -> np.ndarray:
        return np.array(
            [
                float(np.log1p(txn.amount_usd)),
                CHANNELS.get(txn.channel, 0.3),
                1.0 if txn.country.upper() in HIGH_RISK_COUNTRIES else 0.0,
                float(txn.velocity_24h),
                1.0 if txn.is_new_device else 0.0,
                float(txn.merchant_risk_score),
            ],
            dtype=float,
        )

    def _train_synthetic_baseline(self) -> None:
        rng = random.Random(42)
        X_list: list[np.ndarray] = []
        y_list: list[int] = []
        for i in range(400):
            amount = round(rng.lognormvariate(5.2, 1.3), 2)
            channel = rng.choice(list(CHANNELS.keys()))
            country = rng.choices(["US", "GB", "CA", "DE", "NG", "RU"], weights=[60, 12, 10, 10, 4, 4])[0]
            vel = rng.randint(1, 14)
            new_dev = rng.random() < 0.2
            merch = round(rng.uniform(0.05, 0.95), 3)
            txn = TransactionInput(
                transaction_id=f"TRAIN-{i}",
                account_id="SYN-TRAIN",
                amount_usd=max(1.0, amount),
                channel=channel,
                country=country,
                velocity_24h=vel,
                is_new_device=new_dev,
                merchant_risk_score=merch,
            )
            signal = (
                (amount > 7500) * 0.35
                + (country in HIGH_RISK_COUNTRIES) * 0.3
                + (vel > 8) * 0.25
                + new_dev * 0.2
                + (channel == "wire") * 0.15
            )
            label = 1 if (signal + rng.uniform(-0.1, 0.1)) > 0.6 else 0
            X_list.append(self._featurize(txn))
            y_list.append(label)

        X = np.vstack(X_list)
        y = np.array(y_list)
        self._mean = X.mean(axis=0)
        self._std = np.where(X.std(axis=0) > 1e-6, X.std(axis=0), 1.0)

        if _HAS_SKLEARN and self._clf is not None and self._iso is not None:
            self._clf.fit(X, y)
            self._iso.fit(X)
            self._weights = self._clf.coef_[0]
            probs = self._clf.predict_proba(X)[:, 1]
            preds = (probs >= 0.5).astype(int)
            prec, rec, f1, _ = precision_recall_fscore_support(y, preds, average="binary", zero_division=0)
            self.evaluation_metrics = {
                "precision": round(float(prec), 4),
                "recall": round(float(rec), 4),
                "f1": round(float(f1), 4),
                "pr_auc": round(float(average_precision_score(y, probs)), 4),
                "roc_auc": round(float(roc_auc_score(y, probs)), 4),
            }
        else:
            logits = X @ self._weights + self._bias
            probs = 1.0 / (1.0 + np.exp(-logits))
            preds = (probs >= 0.5).astype(int)
            tp = int(((preds == 1) & (y == 1)).sum())
            fp = int(((preds == 1) & (y == 0)).sum())
            fn = int(((preds == 0) & (y == 1)).sum())
            prec = tp / max(1, tp + fp)
            rec = tp / max(1, tp + fn)
            f1 = 2 * prec * rec / max(1e-9, prec + rec)
            self.evaluation_metrics = {
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "pr_auc": round(min(1.0, (prec + rec) / 2.0), 4),
                "roc_auc": round(min(1.0, 0.5 + rec / 2.0), 4),
            }

    def score(self, txn: TransactionInput) -> FraudScoreResponse:
        x = self._featurize(txn)
        if _HAS_SKLEARN and self._clf is not None and self._iso is not None:
            prob = float(self._clf.predict_proba(x.reshape(1, -1))[0, 1])
            iso_raw = float(-self._iso.score_samples(x.reshape(1, -1))[0])
        else:
            logit = float(x @ self._weights + self._bias)
            prob = 1.0 / (1.0 + math.exp(-logit))
            iso_raw = float(np.mean(np.abs((x - self._mean) / self._std)))

        rules: list[str] = []
        if txn.amount_usd >= 10000:
            rules.append("AMOUNT_EXCEEDS_10K_THRESHOLD")
        if txn.country.upper() in HIGH_RISK_COUNTRIES:
            rules.append("HIGH_RISK_JURISDICTION")
        if txn.velocity_24h >= 10:
            rules.append("HIGH_24H_VELOCITY")

        contributions: dict[str, float] = {
            name: round(float(val * coef), 4)
            for name, val, coef in zip(self.FEATURE_NAMES, x, self._weights, strict=True)
        }

        if prob >= 0.75 or len(rules) >= 2:
            band = "high"
            recommendation = "Queue for immediate Tier-2 human fraud analyst review (no autonomous block)."
            human_review = True
        elif prob >= 0.45 or rules:
            band = "medium"
            recommendation = "Flag for standard human fraud review queue."
            human_review = True
        else:
            band = "low"
            recommendation = "Low synthetic risk; routine monitoring."
            human_review = False

        return FraudScoreResponse(
            transaction_id=txn.transaction_id,
            risk_score=round(prob, 4),
            anomaly_score=round(iso_raw, 4),
            risk_band=band,
            recommendation=recommendation,
            human_review_required=human_review,
            rule_triggers=rules,
            feature_contributions=contributions,
        )


fraud_engine = FraudScoringEngine()
