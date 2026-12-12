"""Product Quantization — 부분공간 코드북, 코드, ADC 거리.

16차원 벡터를 m=2·4·8 조각으로 나누고, 각 조각을 16개 중심의 코드로 압축한다.
재구성 오차와 ADC 순위가 m에 따라 어떻게 변하는지, 메모리가 얼마나 줄어드는지 본다.
"""

import numpy as np

rng = np.random.default_rng(3)


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def kmeans(X, k, iters=20, seed=0):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), size=k, replace=False)].astype(float)
    for _ in range(iters):
        labels = ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        for j in range(k):
            members = X[labels == j]
            if len(members):
                C[j] = members.mean(axis=0)
    return C


def train_pq(X, m, ksub=16, seed=0):
    d = X.shape[1]
    assert d % m == 0, "차원은 m으로 나누어떨어져야 합니다"
    sub = d // m
    return [kmeans(X[:, j * sub:(j + 1) * sub], ksub, seed=seed + j) for j in range(m)]


def encode_pq(X, codebooks):
    codes = np.zeros((len(X), len(codebooks)), dtype=np.uint8)
    for j, cb in enumerate(codebooks):
        sub = X.shape[1] // len(codebooks)
        part = X[:, j * sub:(j + 1) * sub]
        codes[:, j] = ((part[:, None, :] - cb[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    return codes


def decode_pq(codes, codebooks):
    parts = [cb[codes[:, j]] for j, cb in enumerate(codebooks)]
    return np.concatenate(parts, axis=1)


def adc(query, codes, codebooks):
    sub = len(query) // len(codebooks)
    total = np.zeros(len(codes))
    for j, cb in enumerate(codebooks):
        qj = query[j * sub:(j + 1) * sub]
        table = ((cb - qj) ** 2).sum(axis=1)
        total += table[codes[:, j]]
    return total


# 16차원, 20개 군집 구조
centers = normalize(rng.normal(size=(20, 16)))
X = normalize(centers[rng.integers(0, 20, size=2000)] + 0.3 * rng.normal(size=(2000, 16)))
queries = normalize(centers[rng.integers(0, 20, size=50)] + 0.3 * rng.normal(size=(50, 16)))
exact = [set(np.argsort(((X - q) ** 2).sum(axis=1))[:10]) for q in queries]

print("[1] m에 따른 압축률·재구성 오차·ADC recall@10")
print("    m  코드바이트  재구성MSE  recall@10")
for m in (2, 4, 8):
    books = train_pq(X, m, ksub=16, seed=1)
    codes = encode_pq(X, books)
    Xhat = decode_pq(codes, books)
    mse = float(((X - Xhat) ** 2).sum(axis=1).mean())
    recalls = []
    for qi, q in enumerate(queries):
        dist = adc(q, codes, books)
        got = set(np.argsort(dist)[:10])
        recalls.append(len(got & exact[qi]) / 10)
    print(f"    {m:>2}  {codes.nbytes / len(X):>9.1f}B  {mse:>10.4f}  {np.mean(recalls):>9.3f}")

print("\n[2] 저장량 비교 (2,000개)")
print("    원본 float32:", X.nbytes, "bytes")
for m in (2, 4, 8):
    books = train_pq(X, m, ksub=16, seed=1)
    codes = encode_pq(X, books)
    book_bytes = sum(cb.nbytes for cb in books)
    print(f"    m={m}: 코드 {codes.nbytes} bytes + 코드북 {book_bytes} bytes")

print("""
[3] 읽을 것
 - m이 커지면 코드가 커지지만 재구성 오차가 줄고 ADC 순위가 원본에 가까워진다.
 - ADC는 질의당 부분공간별 룩업 테이블을 만들어 문서 코드에 인덱싱한다.
   문서 수가 많아도 거리 계산이 m번의 배열 조회로 끝난다.
 - 코드북은 m×ksub×subdim×4바이트다. 문서 수에 비해 작아 무시할 수 있다.
 - PQ는 부분공간 독립을 가정하므로 상관이 강한 차원에서는 오차가 커진다.
   리스코어링으로 순위를 회복하는 이유다.""")
