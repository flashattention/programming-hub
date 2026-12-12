"""예제 1: 수치·범주형 전처리를 파이프라인으로 묶고 평가하기"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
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


def main() -> None:
    X, y = make_churn()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )

    model = build_pipeline()
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    proba = model.predict_proba(X_test)[:, 1]
    print("테스트 양성 비율:", round(float(y_test.mean()), 3))
    print("정확도:", round(float(accuracy_score(y_test, pred)), 3))
    print("ROC AUC:", round(float(roc_auc_score(y_test, proba)), 3))

    names = model.named_steps["preprocess"].get_feature_names_out()
    print("전처리 후 특성 수:", len(names))
    print("앞 5개 특성:", list(names[:5]))


if __name__ == "__main__":
    main()
