"""차원의 저주와 허브 현상 — 차원이 높아지면 거리 차이가 줄어든다.

무작위 단위 벡터 500개와 질의 100개로 차원별 유사도 분포를 잰다.
이것은 합성 데이터의 성질이며, 학습된 임베딩의 품질을 그대로 예측하지 않는다.
"""

import numpy as np

rng = np.random.default_rng(0)
n_docs, n_queries = 500, 100

print("[1] 차원별 최근접·최원거리 유사도 폭 (무작위 단위 벡터)")
print("    dim   max    min    폭     평균 1위 공유율")
for d in (2, 10, 100, 384, 1000):
    docs = rng.normal(size=(n_docs, d))
    docs /= np.linalg.norm(docs, axis=1, keepdims=True)
    queries = rng.normal(size=(n_queries, d))
    queries /= np.linalg.norm(queries, axis=1, keepdims=True)
    sims = queries @ docs.T
    tops = sims.argmax(axis=1)
    _, counts = np.unique(tops, return_counts=True)
    hub_share = counts.max() / n_queries
    spread = sims.max(axis=1) - sims.min(axis=1)
    print(f"    {d:>4}  {sims.max():.3f}  {sims.min():.3f}  {spread.mean():.3f}  {sims.max(axis=1).mean():.3f}  {hub_share:.2f}")

print("""
[2] 읽을 것
 - 차원이 커질수록 최근접과 최원거리의 유사도 차이(폭)가 줄어든다.
   모든 점이 비슷하게 멀어져 '가장 가까운 점'의 변별력이 약해진다.
 - 평균 1위 공유율이 높다는 것은 소수 문서가 많은 질의의 1위를 독식한다는 뜻이다.
   이것이 허브 현상의 거친 지표다.
 - 실제 임베딩은 학습된 저차원 구조를 가져 무작위 벡터보다 완화된다.
   그래서 '차원이 높으면 무조건 좋다'도, '차원을 줄이면 무조건 나쁘다'도 아니다.
 - 차원을 바꾸면 반드시 같은 골든셋으로 recall@k를 다시 잰다.""")

print("\n[3] 실제 임베딩에서 허브가 얼마나 나오는가 (해시 목 임베딩)")
from hublab import embed

docs = [f"고객 문의 {i}: 반품 배송비와 환불 기간 안내" for i in range(200)]
for i in range(0, 200, 7):
    docs[i] = f"상품 {i}의 교환 재고와 배송 일정 안내"
vecs = embed.encode(docs, backend="hash")
queries = embed.encode([f"문의 {i} 처리" for i in range(40)], kind="query", backend="hash")
tops = (queries @ vecs.T).argmax(axis=1)
_, counts = np.unique(tops, return_counts=True)
print("    가장 많이 뽑힌 문서가 전체 질의의", f"{counts.max() / len(queries):.1%}", "를 차지")
print("    서로 다른 1위 문서 수:", len(counts), "/", len(queries))
