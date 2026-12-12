"""예제 2: 기준선, 교차 검증, 그리드 탐색 비교"""

from sklearn.datasets import make_classification
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(
    n_samples=600,
    n_features=8,
    n_informative=5,
    n_redundant=0,
    weights=[0.75, 0.25],
    flip_y=0.02,
    random_state=7,
)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=42
)

baseline = DummyClassifier(strategy="most_frequent")
baseline_scores = cross_val_score(baseline, X_train, y_train, cv=5, scoring="roc_auc")
print("기준선 ROC AUC:", round(float(baseline_scores.mean()), 3))

pipe = Pipeline(
    [("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))]
)
scores = cross_val_score(pipe, X_train, y_train, cv=5, scoring="roc_auc")
print("기본 모델 CV:", round(float(scores.mean()), 3), "+/-", round(float(scores.std()), 3))

search = GridSearchCV(
    pipe,
    param_grid={"clf__C": [0.1, 1.0, 10.0], "clf__class_weight": [None, "balanced"]},
    cv=5,
    scoring="roc_auc",
    n_jobs=1,
    return_train_score=True,
)
search.fit(X_train, y_train)
print("최적 파라미터:", search.best_params_)
print("최적 CV ROC AUC:", round(float(search.best_score_), 3))
print("테스트 ROC AUC:", round(float(search.score(X_test, y_test)), 3))

for params, mean_score in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"]):
    print(params, round(float(mean_score), 3))
