"""SIF 가중과 첫 주성분 제거.

모든 문장에 공통으로 들어 있는 성분(비등방성)을 인위적으로 넣은 뒤,
첫 주성분을 제거했을 때 관련 문장의 순위가 어떻게 달라지는지 확인한다.
"""

import numpy as np

TOPICS = ["환불", "배송", "결제", "교환", "상담"]
SENTENCES = [
    "환불 처리 기간 안내",
    "반품 환불 금액 확인",
    "배송 도착 예정 조회",
    "택배 지연 배송 문의",
    "카드 결제 승인 오류",
    "포인트 결제 취소",
    "교환 반품 접수 방법",
    "상담원 연결 가능 시간",
]
GOLD_TOPIC = [0, 0, 1, 1, 2, 2, 3, 4]

rng = np.random.default_rng(42)
common = np.ones(5) / np.sqrt(5)          # 모든 문장에 공통인 방향
semantic = np.eye(5)                      # 문장별 주제
X = 3.0 * common + 0.6 * semantic[GOLD_TOPIC] + rng.normal(0, 0.03, (len(SENTENCES), 5))
query = 3.0 * common + 0.6 * semantic[0] + rng.normal(0, 0.03, 5)


def normalize(M):
    return M / np.clip(np.linalg.norm(M, axis=1, keepdims=True), 1e-12, None)


def first_directions(M, n=1):
    return np.linalg.svd(M, full_matrices=False)[2][:n]


def remove_components(M, directions):
    out = M.copy()
    for d in directions:
        out -= np.outer(out @ d, d)
    return out


def ranking(M, q, k=4):
    sims = normalize(M) @ normalize(q[None, :])[0]
    return [(SENTENCES[i], round(float(sims[i]), 3)) for i in np.argsort(-sims)[:k]]


print("=== 제거 전 ===")
print("  평균 코사인:", round(float((normalize(X) @ normalize(query[None, :])[0]).mean()), 3))
for name, score in ranking(X, query):
    print(f"  {score:.3f}  {name}")

directions = first_directions(X)
X2 = remove_components(X, directions)
q2 = remove_components(query[None, :], directions)[0]
print("\n=== 첫 주성분 제거 후 ===")
print("  평균 코사인:", round(float((normalize(X2) @ normalize(q2[None, :])[0]).mean()), 3))
for name, score in ranking(X2, q2):
    print(f"  {score:.3f}  {name}")

print("\n=== SIF 가중치 a/(a+p(w)) ===")
counts = np.array([1000, 100, 10, 1], dtype=float)
total = counts.sum()
weights = 1e-3 / (1e-3 + counts / total)
for c, w in zip(counts, weights):
    print(f"  빈도 {int(c):4d} → 가중 {w:.4f}")
print("  → 흔한 단어일수록 작은 가중. TF-IDF보다 부드럽게 줄입니다.")

print("\n읽는 법: 공통 성분을 빼면 모든 문장이 비슷해 보이는 문제가 줄고, 주제가 맞는 문장이 위로 올라옵니다.")
print("실제 SIF는 학습 말뭉치의 단어 빈도와 여러 문장 벡터로 주성분을 계산합니다.")
