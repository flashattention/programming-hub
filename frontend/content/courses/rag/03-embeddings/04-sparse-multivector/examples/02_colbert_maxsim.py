"""ColBERT MaxSim — 토큰 단위 late interaction과 저장량.

질의 토큰마다 문서 토큰 중 가장 유사한 것과의 내적을 구해 합산한다.
단일 벡터(평균 풀링)와 순위가 어떻게 달라지는지, 저장량이 얼마나 커지는지 본다.
"""

import numpy as np

# 2차원 장난감 토큰 벡터 (실제로는 128차원 안팎)
q_tokens = {
    "반품": np.array([1.0, 0.0]),
    "배송비": np.array([0.0, 1.0]),
}
query = ["반품", "배송비"]

docs = {
    "A": ["반품", "배송비"],
    "B": ["반품", "반품", "반품", "배송"],
    "C": ["반품", "배송비", "잡음1", "잡음2", "잡음3"],
}
token_vectors = {
    "반품": np.array([1.0, 0.0]),
    "배송비": np.array([0.0, 1.0]),
    "배송": np.array([0.0, 0.8]),
    "잡음1": np.array([0.7, -0.7]),
    "잡음2": np.array([0.6, -0.8]),
    "잡음3": np.array([0.5, -0.86]),
}


def maxsim(doc: str) -> float:
    total = 0.0
    for qt in query:
        qv = q_tokens[qt]
        total += max(float(qv @ token_vectors[t]) for t in docs[doc])
    return total


def mean_pool(doc: str) -> np.ndarray:
    v = np.mean([token_vectors[t] for t in docs[doc]], axis=0)
    return v / np.linalg.norm(v)


q_mean = np.mean([q_tokens[t] for t in query], axis=0)
q_mean /= np.linalg.norm(q_mean)

print("[1] 질의 토큰:", query)
print("\n[2] 문서별 점수")
print("    doc  토큰 수  MaxSim  평균풀링 코사인")
for name in docs:
    print(f"    {name}    {len(docs[name]):>2}      {maxsim(name):.3f}   {float(mean_pool(name) @ q_mean):.3f}")

print("""
[3] 읽을 것
 - A와 C는 MaxSim이 거의 같다. C에 잡음 토큰이 많아도 질의 토큰 각각이
   가장 잘 맞는 문서 토큰을 찾아내기 때문이다.
 - 평균 풀링은 잡음 토큰에 희석되어 C의 점수가 떨어진다.
 - B는 '반품'이 반복되지만 '배송비' 토큰이 하나뿐이라 MaxSim이 A보다 낮다.
   반복이 관련도를 무한히 올리지 않는 것도 MaxSim의 성질이다.""")

print("\n[4] 저장량")
for n_docs, n_tokens, dim, bpe in [(1_000_000, 80, 128, 2), (1_000_000, 80, 128, 1)]:
    gb = n_docs * n_tokens * dim * bpe / 1e9
    single = n_docs * dim * bpe / 1e9
    print(f"    문서 {n_docs:,}, 토큰 {n_tokens}, {dim}d, {bpe}B → {gb:.1f}GB (단일 벡터 {single:.2f}GB의 {gb / single:.0f}배)")
print("    토큰 수를 줄이거나 차원을 낮추거나, 후보에만 ColBERT를 적용해야 하는 이유다.")
