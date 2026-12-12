"""평균·최대·가중 풀링의 한계.

단어 벡터를 문장 단위로 합쳐 보고, 어순이 바뀐 문장과 부정어가 추가된 문장의
코사인 유사도를 확인한다. 단어 집합이 같으면 평균 벡터가 완전히 같아진다.
"""

import numpy as np

# 6차원 개념 벡터: [배송, 환불, 결제, 긍정, 부정, 중립]
# 설명을 위해 손으로 만든 작은 표다. 실제로는 말뭉치에서 학습한다.
E = {
    "배송": np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    "택배": np.array([0.8, 0.0, 0.0, 0.1, 0.0, 0.1]),
    "환불": np.array([0.0, 1.0, 0.0, 0.0, 0.0, 0.0]),
    "반품": np.array([0.0, 0.8, 0.1, 0.0, 0.0, 0.1]),
    "금액": np.array([0.0, 0.6, 0.2, 0.0, 0.0, 0.2]),
    "카드": np.array([0.0, 0.0, 1.0, 0.0, 0.0, 0.0]),
    "결제": np.array([0.0, 0.1, 0.9, 0.0, 0.0, 0.0]),
    "되": np.array([0.2, 0.1, 0.1, 0.4, 0.0, 0.0]),
    "안": np.array([0.0, 0.0, 0.0, 0.0, 0.15, 0.0]),
    "빠르": np.array([0.6, 0.0, 0.0, 0.7, 0.0, 0.0]),
    "사람": np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0]),
    "개": np.array([0.0, 0.0, 0.0, 0.0, 0.0, 1.0]),
    "물": np.array([0.0, 0.0, 0.0, -0.5, 0.5, 0.0]),
}
# 조사·어미가 붙은 표면형 (실제로는 토크나이저가 처리한다)
for _surface, _base in [("환불이", "환불"), ("됐어요", "되"), ("개가", "개"), ("사람을", "사람"),
                        ("사람이", "사람"), ("개를", "개"), ("물었다", "물"), ("배송이", "배송"),
                        ("빨라요", "빠르"), ("정말", "되")]:
    E[_surface] = E[_base]


def mean_pool(words):
    return np.mean([E[w] for w in words], axis=0)


def max_pool(words):
    return np.max([E[w] for w in words], axis=0)


def weighted_pool(words, weights):
    vecs = np.array([E[w] for w in words])
    w = np.array(weights, dtype=float)
    return (vecs * w[:, None]).sum(axis=0) / w.sum()


def cos(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


pairs = [
    ("환불이 됐어요".split(), "환불이 안 됐어요".split()),
    ("개가 사람을 물었다".split(), "사람이 개를 물었다".split()),
    ("배송이 빨라요".split(), "배송이 빨라요 정말".split()),
]

print("=== 같은 단어를 공유하는 문장 쌍 ===")
for a, b in pairs:
    ma, mb = mean_pool(a), mean_pool(b)
    print(f"  {' '.join(a):<16} vs {' '.join(b):<16}")
    print(f"    평균 {cos(ma, mb):.3f}  최대 {cos(max_pool(a), max_pool(b)):.3f}")

print("\n=== 순서만 바꾼 두 문장의 벡터 ===")
a = "개가 사람을 물었다".split()
b = "사람이 개를 물었다".split()
print("  평균 벡터가 같은가:", np.allclose(mean_pool(a), mean_pool(b)))
print("  '개'와 '사람'의 단어 벡터가 같아서 순서 정보가 사라집니다.")

print("\n=== 부정어를 넣어도 평균은 거의 변하지 않는다 ===")
pos = "환불이 됐어요".split()
neg = "환불이 안 됐어요".split()
print(f"  평균 풀링 코사인: {cos(mean_pool(pos), mean_pool(neg)):.3f}")
w = np.ones(len(neg)); w[neg.index("안")] = 0.2
print(f"  '안'의 가중을 0.2로 낮추면: {cos(mean_pool(pos), weighted_pool(neg, w)):.3f}")
print("  → 부정어의 가중을 줄이면 오히려 더 비슷해집니다. 평균 풀링에서 부정은 방향이 아니라 크기 문제로 취급되기 때문입니다.")
print("\n→ 평균 풀링은 단어 가방이다. 어순·부정·수식 관계를 표현하려면 문맥 임베딩이 필요하다.")
