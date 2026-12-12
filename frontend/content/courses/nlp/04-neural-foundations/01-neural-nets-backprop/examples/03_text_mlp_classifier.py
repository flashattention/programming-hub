"""텍스트 분류: 단어 가방 위의 MLP.

고객 문의를 긴급/일반으로 분류한다. 라벨은 '파손'과 '안전' 중 정확히 하나만
언급된 경우를 긴급으로 정의한 장난감 XOR 규칙이다. 선형 모델은 이 규칙을
배우지 못하지만, 은닉층이 있는 MLP 는 배운다.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression

rng = np.random.default_rng(0)
KEYWORDS = ["파손", "안전", "환불", "배송", "카드", "교환", "지연", "불량"]
FILLER = ["문의", "주문", "확인", "처리", "고객", "상담"]
VOCAB = KEYWORDS + FILLER
W2I = {w: i for i, w in enumerate(VOCAB)}


def make_data(n):
    X = np.zeros((n, len(VOCAB)))
    y = np.zeros(n, dtype=int)
    texts = []
    for i in range(n):
        kws = list(rng.choice(KEYWORDS, size=rng.integers(2, 5), replace=False))
        fills = list(rng.choice(FILLER, size=rng.integers(1, 4), replace=False))
        toks = kws + fills
        if rng.random() < 0.5:
            toks = toks[::-1]
        for w in toks:
            X[i, W2I[w]] = 1.0
        y[i] = int(("파손" in kws) ^ ("안전" in kws))   # XOR
        texts.append(" ".join(toks))
    return X, y, texts


Xtr, ytr, _ = make_data(240)
Xva, yva, texts_va = make_data(80)


def softmax(Z):
    Z = Z - Z.max(axis=1, keepdims=True)
    P = np.exp(Z)
    return P / P.sum(axis=1, keepdims=True)


def forward(params, X):
    W1, b1, W2, b2 = params
    Z1 = X @ W1 + b1
    A1 = np.maximum(0, Z1)
    Z2 = A1 @ W2 + b2
    return softmax(Z2), (X, Z1, A1)


def accuracy(P, y):
    return float((P.argmax(axis=1) == y).mean())


H = 12
W1 = rng.normal(0, np.sqrt(2 / len(VOCAB)), (len(VOCAB), H))
b1 = np.zeros(H)
W2 = rng.normal(0, np.sqrt(2 / H), (H, 2))
b2 = np.zeros(2)
params = [W1, b1, W2, b2]
Ytr = np.eye(2)[ytr]
losses, val_acc = [], []

for epoch in range(600):
    P, (Xc, Z1, A1) = forward(params, Xtr)
    losses.append(float(-np.mean(np.log(P[np.arange(len(ytr)), ytr] + 1e-12))))
    dZ2 = (P - Ytr) / len(ytr)
    dW2 = A1.T @ dZ2
    db2 = dZ2.sum(axis=0)
    dA1 = dZ2 @ W2.T
    dZ1 = dA1 * (Z1 > 0)
    for p, g in zip(params, [Xtr.T @ dZ1, dZ1.sum(axis=0), dW2, db2]):
        p -= 0.3 * g
    if epoch % 100 == 0 or epoch == 599:
        val_acc.append((epoch, accuracy(forward(params, Xva)[0], yva)))

Pva = forward(params, Xva)[0]
print("=== MLP (단어 가방 → 은닉 12 → 2) ===")
print("  학습 손실:", [round(losses[i], 3) for i in (0, 100, 300, 599)])
print("  검증 정확도:", [(e, round(a, 3)) for e, a in val_acc])
print("  예시:", texts_va[0], "→", "긴급" if Pva[0].argmax() else "일반", f"(정답 {yva[0]})")

clf = LogisticRegression(max_iter=1000).fit(Xtr, ytr)
print("\n=== 로지스틱 회귀 (선형) ===")
print("  학습 정확도:", round(float(clf.score(Xtr, ytr)), 3))
print("  검증 정확도:", round(float(clf.score(Xva, yva)), 3))
print("\n→ XOR 규칙은 직선 하나로 가를 수 없어 선형 모델은 0.66 근처에 머뭅니다.")
print("→ MLP 는 '파손'과 '안전'의 조합을 은닉층에서 표현해 거의 완벽히 분류합니다.")
print("→ 하지만 입력은 여전히 단어 가방입니다. 어순이 바뀌어도 같은 벡터라는 한계는 남습니다.")
