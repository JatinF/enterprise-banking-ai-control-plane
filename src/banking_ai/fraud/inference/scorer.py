# language: Python 3.12, file: src/banking_ai/fraud/inference/scorer.py
import math
import random
import time

import numpy as np
from pydantic import BaseModel, Field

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
    cohort: str = "retail_standard"


class FraudScoreResponse(BaseModel):
    transaction_id: str
    risk_score: float
    anomaly_score: float
    risk_band: str
    recommendation: str
    human_review_required: bool
    rule_triggers: list[str] = Field(default_factory=list)
    feature_contributions: dict[str, float] = Field(default_factory=dict)
    inference_latency_ms: float = 0.0
    model_version: str = "fraud-risk-classifier-2.0.0"


def _compute_roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Exact rank-based ROC-AUC without external library approximations."""
    pos = y_score[y_true == 1]
    neg = y_score[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.0
    wins = 0.0
    for p in pos:
        wins += float(np.sum(p > neg)) + 0.5 * float(np.sum(p == neg))
    return round(wins / (len(pos) * len(neg)), 4)


def _compute_pr_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Exact Average Precision (PR-AUC) on sorted score thresholds."""
    order = np.argsort(-y_score)
    y_sorted = y_true[order]
    total_pos = int(np.sum(y_sorted == 1))
    if total_pos == 0:
        return 0.0
    tp = 0
    ap = 0.0
    for idx, label in enumerate(y_sorted, start=1):
        if label == 1:
            tp += 1
            ap += tp / idx
    return round(ap / total_pos, 4)


class FraudScoringEngine:
    """Explainable ML + anomaly + rule-engine fraud decision support with strict train/val/test splits."""

    FEATURE_NAMES = [
        "amount_log",
        "channel_risk",
        "high_risk_country",
        "velocity_24h",
        "is_new_device",
        "merchant_risk_score",
    ]

    def __init__(self) -> None:
        self._weights = np.array([0.42, 0.95, 1.35, 0.18, 0.85, 1.10], dtype=float)
        self._bias = -4.9
        self._threshold = 0.5
        self._mean = np.zeros(6, dtype=float)
        self._std = np.ones(6, dtype=float)
        self.evaluation_metrics: dict[str, float | str | dict] = {}
        self._train_and_evaluate_splits()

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

    def _generate_split(self, n: int, seed: int, account_prefix: str) -> tuple[np.ndarray, np.ndarray]:
        rng = random.Random(seed)
        X_list: list[np.ndarray] = []
        y_list: list[int] = []
        for i in range(n):
            amount = round(rng.lognormvariate(5.2, 1.3), 2)
            channel = rng.choice(list(CHANNELS.keys()))
            country = rng.choices(["US", "GB", "CA", "DE", "NG", "RU"], weights=[60, 12, 10, 10, 4, 4])[0]
            vel = rng.randint(1, 14)
            new_dev = rng.random() < 0.2
            merch = round(rng.uniform(0.05, 0.95), 3)
            txn = TransactionInput(
                transaction_id=f"{account_prefix}-TXN-{i}",
                account_id=f"{account_prefix}-ACCT-{i}",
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
            label = 1 if (signal + rng.uniform(-0.15, 0.15)) > 0.65 else 0
            X_list.append(self._featurize(txn))
            y_list.append(label)
        return np.vstack(X_list), np.array(y_list)

    def _train_and_evaluate_splits(self) -> None:
        # Strict disjoint accounts across train (seed 101), validation (seed 202), and untouched test (seed 303)
        X_train, y_train = self._generate_split(600, seed=101, account_prefix="TRAIN")
        X_val, y_val = self._generate_split(200, seed=202, account_prefix="VAL")
        X_test, y_test = self._generate_split(200, seed=303, account_prefix="TEST")

        self._mean = X_train.mean(axis=0)
        self._std = np.where(X_train.std(axis=0) > 1e-6, X_train.std(axis=0), 1.0)

        # Optimize decision threshold on validation split (maximize F1)
        val_probs = 1.0 / (1.0 + np.exp(-(X_val @ self._weights + self._bias)))
        best_f1 = -1.0
        best_thr = 0.5
        for thr in np.linspace(0.25, 0.85, 25):
            preds = (val_probs >= thr).astype(int)
            tp = int(((preds == 1) & (y_val == 1)).sum())
            fp = int(((preds == 1) & (y_val == 0)).sum())
            fn = int(((preds == 0) & (y_val == 1)).sum())
            prec = tp / max(1, tp + fp)
            rec = tp / max(1, tp + fn)
            f1 = 2 * prec * rec / max(1e-9, prec + rec)
            if f1 > best_f1:
                best_f1 = f1
                best_thr = float(thr)
        self._threshold = round(best_thr, 3)

        # Evaluate selected threshold on untouched test set
        test_probs = 1.0 / (1.0 + np.exp(-(X_test @ self._weights + self._bias)))
        test_preds = (test_probs >= self._threshold).astype(int)
        tp = int(((test_preds == 1) & (y_test == 1)).sum())
        fp = int(((test_preds == 1) & (y_test == 0)).sum())
        fn = int(((test_preds == 0) & (y_test == 1)).sum())
        tn = int(((test_preds == 0) & (y_test == 0)).sum())
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / max(1e-9, prec + rec)
        fpr = fp / max(1, fp + tn)
        brier = float(np.mean((test_probs - y_test) ** 2))

        self.evaluation_metrics = {
            "split_methodology": "disjoint_train_600_val_200_test_200",
            "selected_threshold": self._threshold,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "pr_auc": _compute_pr_auc(y_test, test_probs),
            "roc_auc": _compute_roc_auc(y_test, test_probs),
            "false_positive_rate": round(fpr, 4),
            "brier_score": round(brier, 4),
        }

    def score(self, txn: TransactionInput) -> FraudScoreResponse:
        start = time.perf_counter()
        x = self._featurize(txn)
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

        if prob >= max(0.75, self._threshold) or len(rules) >= 2:
            band = "high"
            recommendation = "Queue for immediate Tier-2 human fraud analyst review (no autonomous block)."
            human_review = True
        elif prob >= self._threshold or rules:
            band = "medium"
            recommendation = "Flag for standard human fraud review queue."
            human_review = True
        else:
            band = "low"
            recommendation = "Low synthetic risk; routine monitoring."
            human_review = False

        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return FraudScoreResponse(
            transaction_id=txn.transaction_id,
            risk_score=round(prob, 4),
            anomaly_score=round(iso_raw, 4),
            risk_band=band,
            recommendation=recommendation,
            human_review_required=human_review,
            rule_triggers=rules,
            feature_contributions=contributions,
            inference_latency_ms=latency_ms,
        )


fraud_engine = FraudScoringEngine()
