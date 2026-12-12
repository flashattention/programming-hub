"""예제 3: 혼동 행렬, 정밀도·재현율, 임계값 조정"""

from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(
    n_samples=800,
    n_features=10,
    n_informative=5,
    weights=[0.9, 0.1],
    flip_y=0.01,
    random_state=11,
)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=42
)

model = Pipeline(
    [("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))]
)
model.fit(X_train, y_train)
proba = model.predict_proba(X_test)[:, 1]
pred = (proba >= 0.5).astype(int)

print("양성 비율:", round(float(y_test.mean()), 3))
print("혼동 행렬:\n", confusion_matrix(y_test, pred))
print("정밀도:", round(float(precision_score(y_test, pred)), 3))
print("재현율:", round(float(recall_score(y_test, pred)), 3))
print("F1:", round(float(f1_score(y_test, pred)), 3))
print("ROC AUC:", round(float(roc_auc_score(y_test, proba)), 3))
print(classification_report(y_test, pred, digits=3))

# 상위 15%를 대상으로 하면 정밀도와 재현율이 어떻게 바뀌는지 본다.
threshold = sorted(proba)[int(len(proba) * 0.85)]
selected = (proba >= threshold).astype(int)
print("상위 15% 임계값:", round(float(threshold), 3))
print("선별 정밀도:", round(float(precision_score(y_test, selected, zero_division=0)), 3))
print("선별 재현율:", round(float(recall_score(y_test, selected)), 3))

precision, recall, _ = precision_recall_curve(y_test, proba)
print("PR 곡선 길이:", len(precision), len(recall))
