"""스칼라·바이너리 양자화와 리스코어링 — 압축하면 무엇을 잃는가.

같은 데이터에 float32, int8, binary를 적용해 recall@10과 저장 바이트를 비교한다.
binary 후보 100개를 원본 float으로 리스코어링하면 recall이 얼마나 회복되는지 본다.
"""

import numpy as np

rng = np.random.default_rng(4)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def sq_encode(vec):
    scale = float(np.max(np.abs(vec)) / 127.0)
    if scale == 0:
        return np.zeros_like(vec, dtype=np.int8), 1.0
    return np.clip(np.round(vec / scale), -127, 127).astype(np.int8), scale


def sq_decode(codes, scale):
    return codes.astype(np.float32) * scale


def binary(vec):
    return (vec > 0).astype(np.uint8)


centers = normalize(rng.normal(size=(30, 16)))
X = normalize(centers[rng.integers(0, 30, size=1500)] + 0.35 * rng.normal(size=(1500, 16)))
queries = normalize(centers[rng.integers(0, 30, size=60)] + 0.35 * rng.normal(size=(60, 16)))
truth = [set(np.argsort(-(X @ q))[:10]) for q in queries]


def evaluate(scores_fn, k=10):
    recalls = []
    for qi, q in enumerate(queries):
        scores = scores_fn(q)
        got = set(np.argsort(-scores)[:k])
        recalls.append(len(got & truth[qi]) / k)
    return float(np.mean(recalls))


print("[1] float32")
print("    recall@10:", evaluate(lambda q: X @ q))

# int8: 벡터별 scale
codes, scales = zip(*(sq_encode(v) for v in X))
Xq = np.stack([sq_decode(c, s) for c, s in zip(codes, scales)])
print("\n[2] int8 스칼라 양자화")
print("    recall@10:", evaluate(lambda q: Xq @ q))
print("    저장:", Xq.nbytes, "bytes (float", X.nbytes, "bytes )")

# binary + 해밍
bits = binary(X)
print("\n[3] binary")
recalls = []
for qi, q in enumerate(queries):
    qb = binary(q)
    dist = (bits != qb).sum(axis=1)
    got = set(np.argsort(dist)[:10])
    recalls.append(len(got & truth[qi]) / 10)
print("    recall@10:", float(np.mean(recalls)))
print("    저장:", bits.nbytes // 8, "bytes (패킹 시)")

# binary 후보 100개를 원본으로 리스코어링
print("\n[4] binary 후보 100개 → 원본 float 리스코어링")
recalls = []
for qi, q in enumerate(queries):
    qb = binary(q)
    dist = (bits != qb).sum(axis=1)
    cand = np.argsort(dist)[:100]
    reranked = cand[np.argsort(-(X[cand] @ q))]
    recalls.append(len(set(reranked[:10]) & truth[qi]) / 10)
print("    recall@10:", float(np.mean(recalls)))

print("""
[5] 읽을 것
 - int8은 손실이 작아 recall이 거의 유지되고 저장은 1/4이다.
 - binary는 저장이 1/32로 줄지만 순위 손실이 크다. 1차 후보 생성에 적합하다.
 - 후보를 원본으로 리스코어링하면 binary의 recall이 크게 회복된다.
 - 복원 벡터의 노름은 1이 아니다. 코사인/내적 검색에서는 재정규화가 필요하다.""")
