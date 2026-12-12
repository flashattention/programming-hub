---
title: "scikit-learn: 추정기·파이프라인·평가"
summary: "scikit-learn의 fit/predict 추정기 API를 기준으로 전처리 파이프라인, 데이터 누수 방지, 교차 검증과 그리드 탐색, 분류·회귀 지표를 익힙니다. 작은 이탈 예측 모델을 끝까지 만들어 봅니다."
duration: 65
level: 중급
tags: [python, scikit-learn, machine-learning, pipeline, cross-validation, metrics]
requiresKey: false
objectives:
  - 추정기 API의 fit·predict·transform 계약을 설명할 수 있다
  - ColumnTransformer 파이프라인으로 수치·범주형 전처리를 묶을 수 있다
  - 데이터 누수를 피하는 분할·교차 검증 절차를 설계할 수 있다
  - 문제에 맞는 분류·회귀 지표를 선택하고 해석할 수 있다
  - 그리드 탐색으로 하이퍼파라미터를 비교할 수 있다
---

## 왜 필요한가요?

모델을 만드는 일은 `fit()` 한 줄로 끝나지 않습니다. 결측치를 채우고, 범주형 값을 인코딩하고, 스케일을 맞추고, 학습·검증을 나누고, 지표를 해석해야 합니다. 이 과정을 노트북 셀에 흩어 놓으면 재현이 어렵고, 전처리 통계가 테스트 데이터까지 새는 **데이터 누수**가 생깁니다.

scikit-learn은 이 반복을 일관된 API로 정리합니다. 모든 추정기는 `fit`, `predict`, `transform` 계약을 따르고, 전처리와 모델을 `Pipeline`으로 묶을 수 있습니다. 교차 검증과 그리드 탐색은 같은 인터페이스 위에서 동작합니다.

이 강의는 정확도 숫자를 높이는 요령보다 **신뢰할 수 있는 평가**에 초점을 둡니다. 작은 고객 이탈 예측 데이터로 파이프라인을 만들고, 기준선과 비교하며, 불균형 데이터에서 정확도가 왜 오해를 부르는지 확인합니다.

## 핵심 개념 1: 추정기 API

scikit-learn의 객체는 크게 세 가지 메서드를 가집니다.

| 메서드 | 역할 | 예 |
|---|---|---|
| `fit(X, y)` | 학습 | 모델, 스케일러, 인코더 |
| `predict(X)` | 예측 | 분류·회귀 모델 |
| `transform(X)` | 변환 | 스케일러, 인코더, 차원 축소 |
| `fit_transform(X)` | 학습 후 변환 | 전처리 단계 |
| `predict_proba(X)` | 클래스 확률 | 분류 모델(지원 시) |

```python
from sklearn.linear_model import LogisticRegression

X = [[1.0, 10.0], [2.0, 20.0], [3.0, 30.0], [4.0, 40.0]]
y = [0, 0, 1, 1]

model = LogisticRegression()
model.fit(X, y)
print(model.predict([[2.5, 25.0]]))
print(model.predict_proba([[2.5, 25.0]]))
```

- `X`는 2차원(샘플 × 특성), `y`는 1차원입니다. pandas DataFrame을 그대로 넣을 수 있습니다.
- 학습에 사용한 특성 순서와 개수를 예측 때도 유지해야 합니다.
- `fit`은 내부 상태를 바꾸고 `self`를 반환합니다. 같은 객체를 재사용하면 이전 학습이 덮어써집니다.
- 분류 모델마다 `predict_proba` 지원 여부가 다릅니다. SVM은 `probability=True`가 필요할 수 있습니다.

### 훈련·테스트 분리

모델을 학습 데이터로 평가하면 성능이 낙관적으로 나옵니다. 처음 보는 데이터에서의 성능을 추정해야 합니다.

```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
```

- `random_state`를 고정해 재현 가능하게 합니다.
- 분류에서는 `stratify=y`로 클래스 비율을 유지합니다.
- 시계열은 무작위 분할하면 미래 정보가 과거로 새므로 시간 순서로 나눕니다.
- 같은 사용자의 데이터가 훈련·테스트에 모두 들어가지 않도록 그룹 분할을 고려합니다.

### 기준선

모델을 만들기 전에 **가장 단순한 예측**과 비교합니다.

```python
from sklearn.dummy import DummyClassifier

baseline = DummyClassifier(strategy="most_frequent")
baseline.fit(X_train, y_train)
print(baseline.score(X_test, y_test))
```

불균형 데이터에서 다수 클래스만 찍어도 정확도가 90%를 넘을 수 있습니다. 기준선을 이기지 못하는 복잡한 모델은 의미가 없습니다.

## 핵심 개념 2: 전처리와 파이프라인

전처리는 학습 데이터에서 통계를 계산하고, 그 통계로 검증·테스트 데이터를 변환해야 합니다. 전체 데이터로 스케일러를 fit하면 테스트 데이터의 평균·분산이 학습에 새어 들어갑니다.

`Pipeline`은 이 순서를 강제합니다.

```python
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression

pipe = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
    ("clf", LogisticRegression(max_iter=1000)),
])
pipe.fit(X_train, y_train)
pred = pipe.predict(X_test)
```

- `fit`은 각 단계를 순서대로 학습합니다.
- `predict`는 전처리 `transform` 후 마지막 모델의 `predict`를 호출합니다.
- 교차 검증에서도 파이프라인 전체가 fold마다 다시 fit됩니다. 이것이 누수를 막는 핵심입니다.
- 마지막 단계만 추정기이고, 앞 단계는 변환기여야 합니다.

### ColumnTransformer

표 데이터는 수치형과 범주형이 섞여 있습니다. 컬럼별로 다른 전처리를 적용합니다.

```python
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder

numeric = ["age", "monthly_fee", "tenure_months"]
categorical = ["plan", "region"]

preprocess = ColumnTransformer([
    ("num", Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]), numeric),
    ("cat", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ]), categorical),
])
```

- `handle_unknown="ignore"`는 예측 시 처음 보는 범주를 0으로 인코딩합니다. 운영에서는 반드시 필요합니다.
- `OneHotEncoder(sparse_output=False)`로 밀집 배열을 얻을 수 있지만, 범주가 많으면 메모리가 커집니다.
- 컬럼 이름을 문자열로 지정하면 DataFrame에서 동작합니다. numpy 배열이면 인덱스로 지정합니다.
- `remainder="drop"`이 기본입니다. 사용하지 않는 컬럼이 실수로 빠지지 않았는지 확인합니다.

```mermaid
flowchart LR
    D["원본 DataFrame"] --> N["수치형<br/>결측치 중앙값 → 표준화"]
    D --> C["범주형<br/>최빈값 → 원핫"]
    N --> M["모델"]
    C --> M
    M --> P["예측·확률"]
```

전처리와 모델을 하나의 객체로 저장하면 배포할 때 같은 변환을 재현할 수 있습니다.

## 핵심 개념 3: 교차 검증

테스트 세트를 한 번만 나누면 분할 운에 따라 성능이 흔들립니다. 교차 검증은 데이터를 여러 fold로 나눠 번갈아 검증합니다.

```python
from sklearn.model_selection import cross_val_score

scores = cross_val_score(pipe, X_train, y_train, cv=5, scoring="roc_auc")
print(scores.mean(), scores.std())
```

- `cv=5`는 5-fold를 의미합니다. 각 fold가 한 번씩 검증됩니다.
- 분류에서는 기본적으로 층화 fold를 사용합니다.
- `scoring`을 명시하지 않으면 추정기의 기본 점수(분류는 정확도)를 씁니다.
- 점수의 평균과 표준편차를 함께 봅니다. 표준편차가 크면 데이터가 적거나 분할이 불안정합니다.
- 시계열은 `TimeSeriesSplit`, 그룹은 `GroupKFold`를 사용합니다.

### 분할 전략 선택

문제의 데이터 생성 과정을 먼저 생각합니다. 같은 사용자의 여러 행이 있다면 `GroupKFold`로 사용자 단위를 나눠야 합니다. 그렇지 않으면 같은 사용자의 행이 훈련과 검증에 모두 들어가 성능이 부풀려집니다. 시간에 따라 분포가 바뀌는 데이터는 무작위 분할 대신 과거로 학습하고 미래로 검증합니다. `TimeSeriesSplit`은 앞쪽 구간을 학습, 뒤쪽 구간을 검증으로 반복합니다.

계층화는 분류에서 클래스 비율을 유지합니다. 다중 분류에서 일부 클래스가 매우 적으면 `StratifiedKFold`가 필수적입니다. 회귀에서는 타깃 구간을 나눠 층화하거나, 무작위 분할 후 타깃 분포를 확인합니다.

검증 세트와 테스트 세트의 역할도 구분합니다. 검증 세트는 하이퍼파라미터·임계값·모델 선택에 반복 사용하고, 테스트 세트는 최종 확인에 한 번 사용합니다. 테스트 세트를 여러 번 보면 사실상 학습 데이터가 됩니다.

### 그리드 탐색

하이퍼파라미터 조합을 교차 검증으로 비교합니다.

```python
from sklearn.model_selection import GridSearchCV

search = GridSearchCV(
    pipe,
    param_grid={
        "clf__C": [0.1, 1.0, 10.0],
        "clf__class_weight": [None, "balanced"],
    },
    cv=5,
    scoring="roc_auc",
    n_jobs=1,
)
search.fit(X_train, y_train)
print(search.best_params_, search.best_score_)
```

- 파이프라인 단계 이름과 파라미터를 `__`로 연결합니다.
- `n_jobs`는 병렬 프로세스 수입니다. 작은 데이터에서는 1이 오히려 빠를 수 있습니다.
- 탐색 결과를 다시 테스트 세트로 평가하면 낙관적입니다. 최종 성능은 한 번만 사용할 테스트 세트나 중첩 교차 검증으로 확인합니다.
- 탐색 공간이 크면 시간이 급격히 늘어납니다. `RandomizedSearchCV`나 베이지안 최적화를 고려합니다.

> [!WARNING]
> 전처리, 특성 선택, 불균형 처리까지 모두 교차 검증 안에서 fit되어야 합니다. 테스트 세트로 스케일러를 fit하거나, 전체 데이터로 특성 선택을 하면 누수가 생깁니다.

## 핵심 개념 4: 분류 지표

정확도는 전체 중 맞힌 비율입니다. 클래스가 불균형하면 유용성이 떨어집니다.

| 지표 | 의미 | 주의 |
|---|---|---|
| Accuracy | 전체 정답 비율 | 불균형에서 과대평가 |
| Precision | 양성이라고 한 것 중 실제 양성 | 오탐 비용이 클 때 |
| Recall | 실제 양성 중 찾아낸 비율 | 놓치면 큰일일 때 |
| F1 | Precision·Recall 조화평균 | 둘의 균형 |
| ROC AUC | 임계값 전반의 분류 능력 | 불균형에서 낙관적일 수 있음 |
| PR AUC | Precision-Recall 곡선 면적 | 양성이 드물 때 유용 |

```python
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score

pred = search.predict(X_test)
proba = search.predict_proba(X_test)[:, 1]
print(confusion_matrix(y_test, pred))
print(classification_report(y_test, pred, digits=3))
print("ROC AUC:", roc_auc_score(y_test, proba))
```

- 혼동 행렬로 어떤 오류가 많은지 먼저 봅니다.
- 이탈 예측에서 놓친 이탈(거짓 음성)과 불필요한 쿠폰(거짓 양성)의 비용이 다릅니다. 비즈니스 비용에 맞춰 임계값을 조정합니다.
- `predict`는 기본 임계값 0.5를 씁니다. 확률을 활용하면 상위 N명만 캠페인 대상으로 삼을 수 있습니다.
- `classification_report`의 support로 각 클래스 표본 수를 확인합니다.

## 핵심 개념 5: 회귀 지표

회귀에서는 오차의 크기와 단위를 봅니다.

| 지표 | 의미 | 특징 |
|---|---|---|
| MAE | 평균 절대 오차 | 이상치에 덜 민감, 단위 해석 쉬움 |
| RMSE | 평균 제곱 오차의 제곱근 | 큰 오차에 민감 |
| R² | 분산 설명 비율 | 음수가 될 수 있음 |
| MAPE | 평균 절대 백분율 오차 | 0에 가까운 값에서 폭발 |

```python
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

pred = model.predict(X_test)
print("MAE:", mean_absolute_error(y_test, pred))
print("RMSE:", mean_squared_error(y_test, pred) ** 0.5)
print("R2:", r2_score(y_test, pred))
```

제곱근을 직접 씌우면 scikit-learn 버전에 따른 `squared` 인자 차이를 피할 수 있습니다. 지표는 단위와 함께 보고합니다. "MAE 1,200원"이 "MAE 0.12"보다 이해하기 쉽습니다.

## 핵심 개념 6: 모델 저장과 재현성

학습한 파이프라인 전체를 저장해야 전처리까지 재현됩니다.

```python
import joblib

joblib.dump(search.best_estimator_, "churn_pipeline.joblib")
loaded = joblib.load("churn_pipeline.joblib")
print(loaded.predict(X_test.head(3)))
```

- 모델 파일에는 학습 시점의 라이브러리 버전·특성 스키마·전처리 통계가 함께 있어야 합니다.
- 운영에서는 모델 버전, 학습 데이터 버전, 코드 커밋, 평가 지표를 함께 기록합니다.
- `pickle`은 임의 코드 실행 위험이 있으므로 신뢰할 수 없는 파일을 로드하지 않습니다.
- 특성 순서가 바뀌면 예측이 조용히 틀릴 수 있습니다. 입력 스키마를 검증합니다.

▶ 오른쪽 IDE의 examples/01_estimator_pipeline.py 를 실행해 보세요.

## 실무에서는

**문제를 먼저 정의합니다.** 무엇을 예측하는지, 어느 시점의 데이터를 쓰는지, 예측 후 어떤 행동을 하는지 정합니다. 이탈 예측이라면 "이탈 전에 알 수 있는 특성"만 써야 합니다.

**기준선을 만듭니다.** 다수 클래스, 평균값, 규칙 기반과 비교합니다. 기준선보다 나은지 확인하지 않으면 모델의 가치를 알 수 없습니다.

**누수를 의심합니다.** 미래 정보, 타깃에서 파생된 컬럼, 테스트 통계로 fit한 전처리를 찾습니다. 교차 검증 점수가 비현실적으로 높으면 먼저 누수를 봅니다.

**지표를 비즈니스와 연결합니다.** 이탈 방지 캠페인의 비용과 효과를 기준으로 precision/recall의 균형을 정합니다. ROC AUC는 순위 품질을 볼 때 유용하지만, 실제 임계값 결정에는 혼동 행렬과 비용이 필요합니다.

**데이터 분포 변화를 감시합니다.** 입력 특성의 분포, 결측률, 범주 빈도가 학습 시점과 달라지면 성능이 떨어집니다. 예측 분포와 실제 결과를 주기적으로 비교합니다.

**흔한 실수**를 정리합니다.

- 전체 데이터로 전처리를 fit해 누수를 만듭니다.
- 테스트 세트를 하이퍼파라미터 탐색에 사용합니다.
- 불균형 데이터에서 정확도만 봅니다.
- 기준선 없이 복잡한 모델부터 만듭니다.
- 범주형 처리에서 `handle_unknown`을 설정하지 않습니다.
- 학습·서빙의 특성 순서가 다릅니다.
- 모델만 저장하고 전처리를 저장하지 않습니다.
- 미래 정보를 특성으로 넣습니다.

## 정리

- scikit-learn은 `fit`·`predict`·`transform` 계약으로 전처리와 모델을 일관되게 다룹니다.
- `Pipeline`과 `ColumnTransformer`로 전처리 순서를 고정하고 데이터 누수를 막습니다.
- 기준선과 교차 검증으로 성능을 신뢰할 수 있게 비교합니다.
- 분류는 정확도 외에 precision·recall·F1·ROC AUC·PR AUC를, 회귀는 MAE·RMSE·R²를 봅니다.
- 파이프라인 전체를 저장하고, 모델·데이터·코드 버전을 함께 기록합니다.

## 다음 강의 예고

다음 강의 [PyTorch](/courses/python/11-ai-ml-libraries/02-pytorch)에서는 텐서와 autograd, `nn.Module`, 학습 루프를 다룹니다. scikit-learn의 추정기 API와 어떻게 다르고, 언제 딥러닝이 필요한지도 비교합니다.

## 더 읽을거리

- [scikit-learn 사용자 가이드](https://scikit-learn.org/stable/user_guide.html)
- [Pipeline과 ColumnTransformer](https://scikit-learn.org/stable/modules/compose.html)
- [교차 검증](https://scikit-learn.org/stable/modules/cross_validation.html)
- [평가지표](https://scikit-learn.org/stable/modules/model_evaluation.html)
- [scikit-learn — Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html)
