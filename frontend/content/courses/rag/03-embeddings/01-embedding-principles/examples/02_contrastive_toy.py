"""대조 학습 맛보기 — InfoNCE 손실을 경사 하강법으로 줄인다.

질의 3개와 문서 3개를 2차원에 놓고, i번째 질의는 i번째 문서와 가까워지고
나머지 문서와는 멀어지도록 벡터를 직접 학습한다. 실제 모델은 같은 원리를
수억 쌍, 수백 차원, 트랜스포머 인코더로 수행한다.
"""

import numpy as np

rng = np.random.default_rng(7)
n, d, tau = 3, 2, 0.1

Q = rng.normal(size=(n, d))
D = rng.normal(size=(n, d))


def softmax(x):
    x = x - x.max(axis=1, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=1, keepdims=True)


def loss_and_grads(Q, D, tau):
    logits = Q @ D.T / tau
    P = softmax(logits)
    loss = -np.mean(np.log(P[np.arange(n), np.arange(n)] + 1e-12))
    dlogits = (P - np.eye(n)) / n
    dQ = dlogits @ D / tau
    dD = dlogits.T @ Q / tau
    return float(loss), dQ, dD


def sim_matrix(Q, D):
    qn = Q / np.linalg.norm(Q, axis=1, keepdims=True)
    dn = D / np.linalg.norm(D, axis=1, keepdims=True)
    return qn @ dn.T


print("[1] 학습 전 유사도 행렬 (대각이 양성 쌍)")
print(np.round(sim_matrix(Q, D), 3))

lr = 0.3
for step in range(301):
    loss, dQ, dD = loss_and_grads(Q, D, tau)
    Q -= lr * dQ
    D -= lr * dD
    if step % 100 == 0:
        print(f"    step {step:>3}  loss {loss:.4f}")

print("\n[2] 학습 후 유사도 행렬")
S = sim_matrix(Q, D)
print(np.round(S, 3))
print("    대각 원소가 각 행의 최댓값인가?", bool(np.all(S.argmax(axis=1) == np.arange(n))))

print("\n[3] 온도(temperature)의 효과")
for t in (0.05, 0.1, 0.5, 1.0):
    l, _, _ = loss_and_grads(Q, D, t)
    print(f"    tau={t:<4}  loss={l:.4f}")
print("    같은 벡터라도 tau 가 작을수록 정답과 오답의 차이를 크게 벌린다.")
print("    너무 작으면 학습이 불안정해질 수 있어 데이터와 배치 크기에 맞춰 조정한다.")

print("""
[4] 읽을 것
 - InfoNCE 의 분모에는 배치 안 모든 문서가 들어간다. 다른 질문의 정답 문서도
   이 질문에게는 음성(in-batch negative)이 된다.
 - 양성만 가깝게 만들면 모든 벡터가 한 점에 모인다. 음성을 밀어내야
   공간이 넓게 퍼지고 구분력이 생긴다.
 - 실제 모델은 hard negative 를 넣어 '반품 7일'과 '교환 14일' 같은
   미세한 차이를 배운다.""")
