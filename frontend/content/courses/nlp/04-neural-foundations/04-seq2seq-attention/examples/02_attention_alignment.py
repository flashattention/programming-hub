"""Bahdanau 어텐션의 정렬 계산 (numpy).

인코더 상태를 위치의 원-핫 벡터로 두고, 디코더 상태가 역순 위치를 질의할 때
점수 → 소프트맥스 → 문맥 벡터가 어떻게 계산되는지 확인한다.
행은 출력 시점, 열은 입력 위치다.
"""

import numpy as np

T = 6


def bahdanau_score(s_prev, H, Wa, Ua, v):
    return np.tanh(H @ Wa + s_prev @ Ua) @ v


def attention_weights(s_prev, H, Wa, Ua, v):
    e = bahdanau_score(s_prev, H, Wa, Ua, v)
    e = e - e.max()
    a = np.exp(e)
    return a / a.sum()


H = np.eye(T)                 # 인코더 상태: 위치 i 를 나타내는 원-핫
Wa = np.eye(T)
Ua = np.eye(T)
v = -np.ones(T) * 8.0
targets = list(range(T - 1, -1, -1))   # 역순

A = np.zeros((T, T))
contexts = []
for t, pos in enumerate(targets):
    s_prev = H[pos]           # 디코더가 지금 찾는 위치
    a = attention_weights(s_prev, H, Wa, Ua, v)
    A[t] = a
    contexts.append(a @ H)

print("=== 정렬 행렬 (행: 출력 시점, 열: 입력 위치) ===")
print("      " + " ".join(f"x{j}" for j in range(T)))
for t in range(T):
    print(f"  y{t}: " + " ".join(f"{A[t, j]:.2f}" for j in range(T)))

print("\n=== 각 출력 시점의 최대 주의 위치 ===")
for t in range(T):
    print(f"  y{t} → x{int(np.argmax(A[t]))}  (가중치 {A[t].max():.2f})")

print("\n=== 문맥 벡터 ===")
for t in range(T):
    print(f"  c{t}: {np.round(contexts[t], 2)}")

print("\n읽는 법: 출력이 역순이므로 정렬 행렬의 대각선이 반대 방향으로 이동합니다.")
print("가중치 합은 각 행에서 1이고, 문맥 벡터는 인코더 상태의 가중 평균입니다.")
print("실제 모델에서는 Wa, Ua, v 도 학습되어 이 정렬이 데이터에서 나옵니다.")
