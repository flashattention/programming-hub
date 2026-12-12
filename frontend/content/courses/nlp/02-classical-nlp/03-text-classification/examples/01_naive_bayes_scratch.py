"""나이브 베이즈 분류기를 numpy 로 직접 구현합니다.

상품 리뷰 120개(긍정 60, 부정 60)를 형태소로 나누고, 단어 개수 행렬로
다항 나이브 베이즈(Multinomial Naive Bayes)를 학습합니다.
"""

from collections import Counter
from pathlib import Path

import numpy as np
from kiwipiepy import Kiwi

# ---- 1. 데이터 읽기와 토큰화 -------------------------------------------------
kiwi = Kiwi()
rows = (Path(__file__).parent.parent / "reviews.tsv").read_text(encoding="utf-8").strip().split("\n")[1:]
labels = [r.split("\t")[0] for r in rows]
texts = [r.split("\t")[1] for r in rows]
docs = [[t.form for t in kiwi.tokenize(x)] for x in texts]

# 4개마다 1개를 평가용으로 떼어 둔다(긍정·부정이 고르게 섞이도록 고정된 규칙으로 분할)
train_idx = [i for i in range(len(docs)) if i % 4 != 3]
test_idx = [i for i in range(len(docs)) if i % 4 == 3]
print(f"학습 {len(train_idx)}개, 평가 {len(test_idx)}개")
print("토큰 예:", docs[0], "\n")

# ---- 2. 단어 개수 행렬 X (문서 × 어휘) ---------------------------------------
vocab = sorted({w for i in train_idx for w in docs[i]})
w2i = {w: j for j, w in enumerate(vocab)}
classes = ["neg", "pos"]


def to_counts(tokens: list[str]) -> np.ndarray:
    v = np.zeros(len(vocab))
    for w in tokens:
        if w in w2i:  # 학습 때 못 본 단어는 버린다
            v[w2i[w]] += 1
    return v


X_train = np.array([to_counts(docs[i]) for i in train_idx])
y_train = np.array([classes.index(labels[i]) for i in train_idx])
X_test = np.array([to_counts(docs[i]) for i in test_idx])
y_test = np.array([classes.index(labels[i]) for i in test_idx])
print(f"X_train 모양 {X_train.shape}  (어휘 {len(vocab)}개)\n")

# ---- 3. 학습 = 세고 나누기 ---------------------------------------------------
alpha = 1.0  # 라플라스 스무딩: 못 본 단어도 확률 0 이 되지 않게
class_count = np.bincount(y_train, minlength=2)
log_prior = np.log(class_count / class_count.sum())  # log P(c)
word_count = np.array([X_train[y_train == c].sum(axis=0) for c in range(2)])  # (2, V)
log_likelihood = np.log((word_count + alpha) / (word_count.sum(axis=1, keepdims=True) + alpha * len(vocab)))
print("=== 학습 결과 ===")
print("P(c):", dict(zip(classes, np.exp(log_prior).round(3))))
print("각 클래스의 P(w|c) 합:", np.exp(log_likelihood).sum(axis=1).round(6), "← 확률분포이므로 1\n")

# 어떤 단어가 어느 쪽 증거가 되는가: log P(w|pos) - log P(w|neg)
ratio = log_likelihood[1] - log_likelihood[0]
order = np.argsort(ratio)
print("부정 쪽 증거가 강한 단어:", [f"{vocab[j]}({ratio[j]:+.2f})" for j in order[:8]])
print("긍정 쪽 증거가 강한 단어:", [f"{vocab[j]}({ratio[j]:+.2f})" for j in order[::-1][:8]], "\n")


# ---- 4. 예측: log P(c) + Σ count(w) · log P(w|c) -----------------------------
def predict_proba(X: np.ndarray) -> np.ndarray:
    joint = X @ log_likelihood.T + log_prior  # (n, 2) 로그 결합확률
    joint -= joint.max(axis=1, keepdims=True)  # 지수 취하기 전에 최댓값을 빼서 넘침 방지
    p = np.exp(joint)
    return p / p.sum(axis=1, keepdims=True)


proba = predict_proba(X_test)
pred = proba.argmax(axis=1)
print(f"=== 평가 정확도: {(pred == y_test).mean():.3f} ===")
for k, i in enumerate(test_idx):
    mark = "O" if pred[k] == y_test[k] else "X"
    print(f"  {mark} 정답 {labels[i]}  P(pos)={proba[k, 1]:.3f}  {texts[i]}")

# ---- 5. 한 문장이 어떻게 판정되는지 뜯어보기 -----------------------------------
sent = "배송은 빨랐지만 품질이 별로예요"
toks = [t.form for t in kiwi.tokenize(sent)]
print(f"\n=== '{sent}' 의 단어별 기여 (log P(w|pos) - log P(w|neg)) ===")
for w in toks:
    if w in w2i:
        print(f"  {w:<4} {ratio[w2i[w]]:+.2f}")
    else:
        print(f"  {w:<4} (어휘에 없음 → 무시)")
print("  사전확률 차이", f"{log_prior[1] - log_prior[0]:+.2f}")
print("  합계", f"{(to_counts(toks) @ ratio) + log_prior[1] - log_prior[0]:+.2f}  (양수면 긍정)")
print("\n자주 나온 단어:", Counter(w for i in train_idx for w in docs[i]).most_common(8))
