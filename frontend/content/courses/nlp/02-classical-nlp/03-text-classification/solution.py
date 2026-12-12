"""실습: 다항 나이브 베이즈와 평가 지표 직접 구현하기

고객 문의를 '배송 / 환불 / 결제' 로 분류하는 나이브 베이즈 분류기를 numpy 로 구현하고,
정밀도·재현율·F1 을 직접 계산합니다. X 는 (문서 수, 어휘 수) 단어 개수 행렬, y 는 클래스 번호 배열입니다.

1. NaiveBayes.fit(X, y)
   - self.classes_ = 정렬된 고유 클래스 배열 (np.unique(y))
   - self.class_log_prior_[c]   = log( 클래스 c 문서 수 / 전체 문서 수 )
   - self.feature_log_prob_[c, j] = log( (클래스 c 에서 단어 j 의 총 개수 + alpha)
                                         / (클래스 c 의 모든 단어 총 개수 + alpha × 어휘 수) )
2. NaiveBayes.joint_log_likelihood(X)
   - (n, 클래스 수) 배열:  X @ feature_log_prob_.T + class_log_prior_
3. NaiveBayes.predict_proba(X)
   - 각 행을 정규화한 사후확률. 로그 값에서 행별 최댓값을 뺀 뒤 exp 를 취하고 행 합으로 나눕니다.
     (그냥 exp 를 취하면 긴 문서에서 0 으로 언더플로합니다.)
4. NaiveBayes.predict(X)
   - 사후확률이 가장 큰 클래스(self.classes_ 의 값)를 반환합니다.
5. precision_recall_f1(y_true, y_pred, positive)
   - positive 클래스에 대한 (정밀도, 재현율, F1) 튜플. 분모가 0 이면 그 값은 0.0.
6. macro_f1(y_true, y_pred)
   - y_true 에 나오는 각 클래스의 F1 을 단순 평균합니다.
"""

import numpy as np


class NaiveBayes:
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha

    def fit(self, X: np.ndarray, y: np.ndarray) -> "NaiveBayes":
        X = np.asarray(X, dtype=float)
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        counts = np.array([(y == c).sum() for c in self.classes_], dtype=float)
        self.class_log_prior_ = np.log(counts / counts.sum())
        word = np.array([X[y == c].sum(axis=0) for c in self.classes_])  # (C, V)
        smoothed = word + self.alpha
        self.feature_log_prob_ = np.log(smoothed / smoothed.sum(axis=1, keepdims=True))
        return self

    def joint_log_likelihood(self, X: np.ndarray) -> np.ndarray:
        return np.asarray(X, dtype=float) @ self.feature_log_prob_.T + self.class_log_prior_

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        jll = self.joint_log_likelihood(X)
        jll = jll - jll.max(axis=1, keepdims=True)
        p = np.exp(jll)
        return p / p.sum(axis=1, keepdims=True)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.classes_[self.joint_log_likelihood(X).argmax(axis=1)]


def precision_recall_f1(y_true, y_pred, positive) -> tuple[float, float, float]:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    tp = int(((y_pred == positive) & (y_true == positive)).sum())
    fp = int(((y_pred == positive) & (y_true != positive)).sum())
    fn = int(((y_pred != positive) & (y_true == positive)).sum())
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def macro_f1(y_true, y_pred) -> float:
    labels = np.unique(np.asarray(y_true))
    return float(np.mean([precision_recall_f1(y_true, y_pred, c)[2] for c in labels]))


# ---- 데이터: 고객 문의(형태소 토큰) -----------------------------------------
TRAIN = [
    ("배송", "배송 이 아직 안 오 았 어요"), ("배송", "택배 가 언제 도착 하 나요"), ("배송", "배송 조회 가 안 되 어요"),
    ("배송", "주소 를 잘못 적 었 어요 배송지 변경"), ("배송", "택배 기사 님 연락 이 없 어요"), ("배송", "배송 이 너무 늦 어요"), ("배송", "배송지 주소 를 바꾸 려면 어떻게 하 나요"),
    ("환불", "환불 은 언제 되 나요"), ("환불", "반품 하 고 환불 받 고 싶 어요"), ("환불", "환불 금액 이 덜 들어오 았 어요"),
    ("환불", "반품 접수 하 었 는데 환불 이 안 되 어요"), ("환불", "불량 이 라 환불 요청 하 어요"),
    ("결제", "카드 결제 가 안 되 어요"), ("결제", "결제 가 두 번 되 었 어요"), ("결제", "무통장 입금 계좌 알려 주 세요"),
    ("결제", "포인트 로 결제 하 고 싶 어요"), ("결제", "결제 취소 하 면 카드 승인 도 취소 되 나요"),
]
TEST = [
    ("배송", "택배 가 아직 안 오 았 어요"), ("배송", "배송지 주소 변경 하 고 싶 어요"),
    ("환불", "반품 하 면 환불 언제 되 나요"), ("환불", "환불 이 덜 되 었 어요"),
    ("결제", "카드 승인 이 두 번 되 었 어요"), ("결제", "결제 하 려는데 카드 가 안 되 어요"),
]
VOCAB = sorted({w for _, s in TRAIN for w in s.split()})


def vectorize(sentences: list[str]) -> np.ndarray:
    idx = {w: j for j, w in enumerate(VOCAB)}
    X = np.zeros((len(sentences), len(VOCAB)))
    for i, s in enumerate(sentences):
        for w in s.split():
            if w in idx:
                X[i, idx[w]] += 1
    return X


if __name__ == "__main__":
    nb = NaiveBayes(alpha=0.5).fit(vectorize([s for _, s in TRAIN]), np.array([c for c, _ in TRAIN]))
    Xt = vectorize([s for _, s in TEST])
    for (gold, s), p, pr in zip(TEST, nb.predict(Xt), nb.predict_proba(Xt)):
        probs = ", ".join(f"{c} {v:.2f}" for c, v in zip(nb.classes_, pr))
        print(f"정답 {gold} 예측 {p}  [{probs}]  {s}")

# ------------------------------------------------------------------ 자가 채점
_rng = np.random.default_rng(42)
for _trial in range(3):
    _X = _rng.poisson(0.7, size=(40, 25)).astype(float)
    _y = _rng.choice(np.array(["a", "b", "c"]), size=40)
    _nb = NaiveBayes(alpha=1.0).fit(_X, _y)
    assert list(_nb.classes_) == ["a", "b", "c"], "fit: classes_ 는 np.unique(y) 처럼 정렬된 고유 클래스여야 합니다"
    _prior = np.array([(_y == c).mean() for c in ["a", "b", "c"]])
    assert np.allclose(np.exp(_nb.class_log_prior_), _prior), "fit: class_log_prior_ 는 log(클래스 문서 수 / 전체 문서 수) 입니다"
    assert _nb.feature_log_prob_.shape == (3, 25), "fit: feature_log_prob_ 의 모양은 (클래스 수, 어휘 수) 입니다"
    assert np.allclose(np.exp(_nb.feature_log_prob_).sum(axis=1), 1.0), "fit: 각 클래스의 P(w|c) 를 어휘 전체에 대해 더하면 1 이어야 합니다"
    _wc = _X[_y == "b"].sum(axis=0)
    assert np.allclose(np.exp(_nb.feature_log_prob_[1]), (_wc + 1) / (_wc.sum() + 25)), "fit: (개수 + alpha) / (총 개수 + alpha × 어휘 수) 를 확인하세요"
    _p = _nb.predict_proba(_X)
    assert _p.shape == (40, 3) and np.allclose(_p.sum(axis=1), 1.0), "predict_proba: 각 행의 확률 합이 1 이어야 합니다"
    assert (_nb.predict(_X) == _nb.classes_[_p.argmax(axis=1)]).all(), "predict: 사후확률이 가장 큰 클래스의 '이름' 을 반환해야 합니다"

_nb2 = NaiveBayes(alpha=0.1).fit(np.array([[3.0, 0.0], [0.0, 2.0]]), np.array([0, 1]))
assert np.isclose(np.exp(_nb2.feature_log_prob_[0, 1]), 0.1 / 3.2), "fit: self.alpha 를 사용해야 합니다(alpha=0.1 → 0.1/3.2)"

_long = np.zeros((1, 25))
_long[0, 0] = 2000.0  # 아주 긴 문서: exp 를 그냥 취하면 0/0 이 됩니다
_pl = NaiveBayes().fit(_X, _y).predict_proba(_long)
assert np.isfinite(_pl).all() and np.isclose(_pl.sum(), 1.0), "predict_proba: 긴 문서에서도 nan 이 나오면 안 됩니다. 행별 최댓값을 빼고 exp 하세요"

assert precision_recall_f1([1, 1, 0, 0, 1], [1, 0, 1, 0, 1], 1) == (2 / 3, 2 / 3, 2 / 3), "precision_recall_f1: TP=2, FP=1, FN=1 인 경우를 확인하세요"
_pr = precision_recall_f1(["a", "a", "b", "b", "b"], ["a", "b", "b", "b", "b"], "b")
assert np.allclose(_pr, (0.75, 1.0, 2 * 0.75 / 1.75)), "precision_recall_f1: 정밀도 = TP/(TP+FP), 재현율 = TP/(TP+FN)"
assert precision_recall_f1([0, 0, 1], [0, 0, 0], 1) == (0.0, 0.0, 0.0), "precision_recall_f1: 양성 예측이 하나도 없으면 정밀도는 0.0 (0으로 나누기 오류 없이)"
assert precision_recall_f1([0, 0, 0], [1, 0, 0], 1) == (0.0, 0.0, 0.0), "precision_recall_f1: 실제 양성이 없으면 재현율은 0.0"
_yt = ["배송"] * 8 + ["안전"] * 2
_yp = ["배송"] * 8 + ["배송", "안전"]
assert np.isclose(macro_f1(_yt, _yp), (2 * (8 / 9) / (8 / 9 + 1) + 2 * 1 * 0.5 / 1.5) / 2), "macro_f1: 클래스별 F1 을 단순 평균합니다"
assert macro_f1(_yt, _yp) < np.mean(np.array(_yt) == np.array(_yp)), "macro_f1: 소수 클래스를 놓치면 정확도보다 낮게 나와야 합니다"

_model = NaiveBayes(alpha=0.5).fit(vectorize([s for _, s in TRAIN]), np.array([c for c, _ in TRAIN]))
_pred = _model.predict(vectorize([s for _, s in TEST]))
assert list(_pred) == [c for c, _ in TEST], f"고객 문의 6건을 모두 맞혀야 합니다. 예측: {list(_pred)}"
assert macro_f1([c for c, _ in TEST], _pred) == 1.0
print("✅ 모든 테스트 통과!")
