"""정답: 이탈 예측 파이프라인과 평가 함수"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC = ["age", "monthly_fee", "tenure_months"]
CATEGORICAL = ["plan", "region"]


def make_churn(n: int = 500, seed: int = 7) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(seed)
    age = rng.integers(18, 70, n).astype(float)
    fee = rng.integers(5000, 50000, n).astype(float)
    tenure = rng.integers(1, 60, n).astype(float)
    plan = rng.choice(["basic", "pro", "enterprise"], n, p=[0.5, 0.35, 0.15])
    region = rng.choice(["서울", "부산", "대구"], n, p=[0.5, 0.3, 0.2])

    logit = (
        -2.2
        + 0.03 * (age - 40)
        + 0.00005 * (fee - 25000)
        - 0.05 * (tenure - 24)
        + np.where(plan == "basic", -0.5, 0.6)
        + np.where(region == "서울", 0.2, 0.0)
    )
    prob = 1 / (1 + np.exp(-logit))
    y = (rng.random(n) < prob).astype(int)

    frame = pd.DataFrame(
        {"age": age, "monthly_fee": fee, "tenure_months": tenure, "plan": plan, "region": region}
    )
    for column in ["age", "monthly_fee"]:
        frame.loc[rng.choice(n, 20, replace=False), column] = np.nan
    for column in ["plan", "region"]:
        frame.loc[rng.choice(n, 10, replace=False), column] = None
    return frame, y


def build_pipeline() -> Pipeline:
    numeric = Pipeline(
        [("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
    )
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocess = ColumnTransformer(
        [("num", numeric, NUMERIC), ("cat", categorical, CATEGORICAL)]
    )
    return Pipeline(
        [("preprocess", preprocess), ("clf", LogisticRegression(max_iter=1000, random_state=42))]
    )


def evaluate(model, X_train, y_train, X_test, y_test) -> dict:
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    proba = model.predict_proba(X_test)[:, 1]
    return {
        "accuracy": float(accuracy_score(y_test, pred)),
        "roc_auc": float(roc_auc_score(y_test, proba)),
        "precision": float(precision_score(y_test, pred)),
        "recall": float(recall_score(y_test, pred)),
    }


if __name__ == "__main__":
    try:
        X, y = make_churn()
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, stratify=y, random_state=42
        )

        model = build_pipeline()
        assert "preprocess" in model.named_steps, "전처리 단계 이름은 preprocess 여야 합니다"
        assert "clf" in model.named_steps, "분류기 단계 이름은 clf 여야 합니다"

        metrics = evaluate(model, X_train, y_train, X_test, y_test)
        assert metrics["accuracy"] >= 0.75, f"정확도가 너무 낮습니다: {metrics['accuracy']:.3f}"
        assert metrics["roc_auc"] >= 0.75, f"ROC AUC가 너무 낮습니다: {metrics['roc_auc']:.3f}"
        assert metrics["precision"] >= 0.5, f"정밀도가 너무 낮습니다: {metrics['precision']:.3f}"
        assert metrics["recall"] >= 0.15, f"재현율이 너무 낮습니다: {metrics['recall']:.3f}"

        unseen = X_test.iloc[[0]].copy()
        unseen["plan"] = "platinum"
        unseen["region"] = "제주"
        prediction = model.predict(unseen)
        assert int(prediction[0]) in (0, 1), "처음 보는 범주에서도 예측해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
