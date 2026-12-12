"""벡터 공간과 유사도 — 코사인·내적·L2, 정규화, 그리고 해시 임베딩의 한계.

해시 임베딩은 글자 n-gram만 보므로 의미 유사도를 흉내 내지 못한다.
실제 모델에서 무엇이 달라지는지 상상할 수 있도록, 같은 뜻·다른 글자의
낱말이 왜 낮은 점수를 받는지 함께 확인한다.
"""

import numpy as np
from hublab import embed

docs = [
    "반품은 상품을 받은 날부터 7일 이내에 신청할 수 있습니다.",
    "교환은 상품을 받은 날부터 14일 이내에 신청할 수 있습니다.",
    "단순 변심 반품의 왕복 배송비는 6,000원입니다.",
    "환불은 검수 후 영업일 기준 3일 이내에 처리됩니다.",
]
vectors = embed.encode(docs, backend="hash")
print("[1] 모양과 노름")
print("    shape:", vectors.shape, "dtype:", vectors.dtype)
print("    각 행의 L2 노름:", np.round(np.linalg.norm(vectors, axis=1), 4))
print("    → hublab.embed 는 이미 L2 정규화된 벡터를 돌려준다.")

q = embed.encode("반품 기간은 며칠인가요?", kind="query", backend="hash")[0]


def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


print("\n[2] 같은 두 벡터를 세 가지 방식으로")
a, b = vectors[0], vectors[1]
print(f"    코사인       : {cosine(a, b):.4f}")
print(f"    내적         : {float(a @ b):.4f}")
print(f"    L2 거리      : {float(np.linalg.norm(a - b)):.4f}")
print("    정규화된 벡터에서는 내적 = 코사인이다. L2 거리는 작을수록 가깝다.")

print("\n[3] 정규화가 순위를 바꾼다")
raw = np.array([[3.0, 0.0], [0.5, 0.5]])          # 첫 벡터가 길다
scaled = raw * np.array([[10.0], [1.0]])           # 길이만 10배로
query = np.array([1.0, 0.0])
print("    원래 내적      :", raw @ query)
print("    길이를 키운 뒤 :", scaled @ query, "→ 길이만으로 1위가 바뀐다")
normed = scaled / np.linalg.norm(scaled, axis=1, keepdims=True)
print("    정규화 후 내적 :", np.round(normed @ query, 4), "→ 방향만 남는다")

print("\n[4] 해시 임베딩이 못 하는 것: 같은 뜻, 다른 글자")
pairs = [("배송", "택배"), ("환불", "환급"), ("반품", "반송"), ("쿠폰", "할인권")]
for x, y in pairs:
    vx, vy = embed.encode([x, y], backend="hash")
    print(f"    {x} · {y}: 코사인 {float(vx @ vy):.3f}")
print("    → 글자가 거의 겹치지 않아 낮다. 실제 의미 임베딩은 이 쌍을 가깝게 놓는다.")
print("      이 예제의 결론은 '해시가 나쁘다'가 아니라, 임베딩의 품질이 검색 품질을 좌우한다는 것이다.")

print("\n[5] 질문과 문서의 순위")
scores = vectors @ q
for i in np.argsort(-scores):
    print(f"    {scores[i]:.3f}  {docs[i][:52]}")
