"""HNSW 파라미터 스윕 — M, efConstruction, efSearch의 상호작용.

02_hnsw_layers.py 의 HNSW 구현을 불러와 같은 데이터에서 여러 설정을 비교한다.
 - M: 노드당 이웃 수 (메모리·recall)
 - efConstruction: 삽입 시 후보 수 (그래프 품질·구축 시간)
 - efSearch: 검색 시 후보 수 (recall·지연)
"""

import importlib.util
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("hnsw_mod", Path(__file__).resolve().parent / "02_hnsw_layers.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
HNSW = mod.HNSW

rng = np.random.default_rng(11)
n, d = 1000, 8
centers = rng.normal(size=(25, d))
centers /= np.linalg.norm(centers, axis=1, keepdims=True)
X = centers[rng.integers(0, 25, size=n)] + 0.4 * rng.normal(size=(n, d))
queries = centers[rng.integers(0, 25, size=60)] + 0.4 * rng.normal(size=(60, d))
truth = [set(np.argsort(((X - q) ** 2).sum(axis=1))[:10]) for q in queries]

print("[1] 설정별 구축 결과와 efSearch 스윕")
print("    M   efC   efS  recall@10  거리계산  링크수/노드  링크MB")
for M in (8, 16):
    for efC in (50, 150):
        h = HNSW(X, M=M, ef_construction=efC, seed=1).build()
        links = sum(len(v) for lay in h.layers for v in lay.values())
        for ef in (20, 50, 100):
            recalls, calls = [], []
            for q, t in zip(queries, truth):
                got = h.search(q, k=10, ef=ef)
                recalls.append(len(set(got) & t) / 10)
                calls.append(h.distance_calls)
            print(f"    {M:>2}  {efC:>4}  {ef:>3}  {np.mean(recalls):>9.3f}  {np.mean(calls):>8.1f}  {links / n:>10.1f}  {links * 4 / 1e6:>6.2f}")
        print()

print("""
[2] 읽을 것
 - M을 키우면 같은 efSearch에서 recall이 오르는 경향이 있지만, 링크 메모리와 구축 시간이 늘어난다.
 - efConstruction을 키우면 그래프가 좋아져 낮은 efSearch에서도 recall이 오를 수 있다.
 - efSearch는 검색할 때만 바꿀 수 있어 운영 중 지연·recall을 조정하는 손잡이다.
 - 링크 수는 실제 그래프에 따라 다르다. 위 표는 이 데이터의 측정값이다.
 - 표의 숫자를 그대로 일반화하지 말고, 자기 데이터·차원·필터 조건에서 다시 잰다.""")
