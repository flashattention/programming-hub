"""실습: k-means, Product Quantization, ADC 거리

1. kmeans(X, k, iters=20, seed=0)
   (n, d) 데이터를 k개 중심으로 군집화해 (k, d) 중심 배열을 돌려줍니다.
   - 무작위로 k개 점을 초기 중심으로 뽑습니다(시드 고정).
   - 각 점을 가장 가까운 중심에 할당하고, 중심을 구성원의 평균으로 갱신합니다.
   - 빈 클러스터는 가장 먼 점으로 중심을 교체합니다.
   - k > n 이면 ValueError.

2. assign(X, centers)
   각 점에서 가장 가까운 중심의 인덱스 (n,) 를 돌려줍니다. L2 제곱 기준.

3. train_pq(X, m, ksub=16, iters=10, seed=0)
   차원 d 를 m개 부분공간으로 나누고, 각 부분공간에서 ksub개 중심을 k-means로 학습합니다.
   - d % m != 0 이면 ValueError
   - ksub > 256 이면 ValueError (코드는 uint8)
   - 반환: 길이 m 의 리스트, 각 원소는 (ksub, d/m) 중심 배열

4. encode_pq(X, codebooks)
   각 부분벡터를 가장 가까운 중심의 인덱스로 바꿔 (n, m) uint8 코드를 돌려줍니다.

5. decode_pq(codes, codebooks)
   코드를 중심 벡터로 복원해 (n, d) 배열을 돌려줍니다.

6. adc(query, codes, codebooks)
   질의를 압축하지 않고, 부분공간별 룩업 테이블로 문서 코드의 근사 L2 제곱 거리 (n,) 를 계산합니다.
"""

import numpy as np
from hublab import embed


def kmeans(X, k: int, iters: int = 20, seed: int = 0):
    X = np.asarray(X, dtype=float)
    if k > len(X):
        raise ValueError("k 는 데이터 수보다 클 수 없습니다")
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), size=k, replace=False)].copy()
    for _ in range(iters):
        labels = assign(X, C)
        for j in range(k):
            members = X[labels == j]
            if len(members):
                C[j] = members.mean(axis=0)
            else:
                far = int(np.argmax(((X - C[labels]) ** 2).sum(axis=1)))
                C[j] = X[far]
    return C


def assign(X, centers):
    X = np.asarray(X, dtype=float)
    C = np.asarray(centers, dtype=float)
    return ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)


def train_pq(X, m: int, ksub: int = 16, iters: int = 10, seed: int = 0):
    X = np.asarray(X, dtype=float)
    if X.shape[1] % m != 0:
        raise ValueError("차원은 m 으로 나누어떨어져야 합니다")
    if not 1 <= ksub <= 256:
        raise ValueError("ksub 은 1~256 이어야 합니다")
    sub = X.shape[1] // m
    return [kmeans(X[:, j * sub:(j + 1) * sub], ksub, iters=iters, seed=seed + j) for j in range(m)]


def encode_pq(X, codebooks):
    X = np.asarray(X, dtype=float)
    m = len(codebooks)
    sub = X.shape[1] // m
    codes = np.zeros((len(X), m), dtype=np.uint8)
    for j, cb in enumerate(codebooks):
        codes[:, j] = assign(X[:, j * sub:(j + 1) * sub], cb)
    return codes


def decode_pq(codes, codebooks):
    return np.concatenate([cb[codes[:, j]] for j, cb in enumerate(codebooks)], axis=1)


def adc(query, codes, codebooks):
    query = np.asarray(query, dtype=float)
    m = len(codebooks)
    sub = len(query) // m
    total = np.zeros(len(codes), dtype=float)
    for j, cb in enumerate(codebooks):
        qj = query[j * sub:(j + 1) * sub]
        table = ((cb - qj) ** 2).sum(axis=1)
        total += table[codes[:, j]]
    return total


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    X = rng.normal(size=(100, 8))
    C = kmeans(X, 4, seed=1)
    print("중심:", C.shape, "라벨:", np.bincount(assign(X, C)))

    # ------------------------------------------------------------------ 자가 채점
    # 1) k-means
    rng = np.random.default_rng(0)
    A = rng.normal(loc=-3.0, size=(50, 2))
    B = rng.normal(loc=3.0, size=(50, 2))
    X = np.vstack([A, B])
    C = kmeans(X, 2, iters=30, seed=0)
    assert C.shape == (2, 2), f"중심 모양: {C.shape}"
    assert np.isfinite(C).all(), "중심에 NaN/Inf 가 있으면 안 됩니다"
    labels = assign(X, C)
    assert len(set(labels[:50])) == 1 and len(set(labels[50:])) == 1, "두 군집이 섞이지 않아야 합니다"
    assert labels[0] != labels[-1], "멀리 떨어진 두 점은 다른 중심에 할당"
    try:
        kmeans(X, 200)
    except ValueError:
        pass
    else:
        raise AssertionError("k > n 이면 ValueError 를 일으켜야 합니다")

    # 2) PQ 학습·인코딩·디코딩
    X = rng.normal(size=(300, 8))
    books = train_pq(X, m=4, ksub=8, seed=1)
    assert len(books) == 4 and all(cb.shape == (8, 2) for cb in books), [cb.shape for cb in books]
    codes = encode_pq(X, books)
    assert codes.shape == (300, 4) and codes.dtype == np.uint8, (codes.shape, codes.dtype)
    assert codes.max() < 8, "코드는 ksub 미만이어야 합니다"
    Xhat = decode_pq(codes, books)
    assert Xhat.shape == X.shape, f"복원 모양: {Xhat.shape}"
    mse = float(((X - Xhat) ** 2).sum(axis=1).mean())
    assert mse < float((X ** 2).sum(axis=1).mean()), "복원 오차가 원본 분산보다 작아야 합니다"
    for bad_m in (3, 5):
        try:
            train_pq(X, m=bad_m)
        except ValueError:
            pass
        else:
            raise AssertionError("d % m != 0 이면 ValueError")
    try:
        train_pq(X, m=4, ksub=300)
    except ValueError:
        pass
    else:
        raise AssertionError("ksub > 256 이면 ValueError (uint8 코드)")

    # 3) ADC = 복원 벡터와의 L2 제곱 거리
    q = rng.normal(size=8)
    approx = adc(q, codes, books)
    exact_on_recon = ((Xhat - q) ** 2).sum(axis=1)
    assert approx.shape == (300,), approx.shape
    assert np.allclose(approx, exact_on_recon), "ADC 는 복원 벡터와의 L2 제곱 거리와 같아야 합니다"
    assert np.all(approx >= 0), "거리는 음수가 아닙니다"

    # 실제 임베딩에서도 코드가 만들어지는지
    vecs = embed.encode(["반품은 7일 이내입니다.", "배송비는 6,000원입니다.", "환불은 3일 이내입니다."], backend="hash")
    books2 = train_pq(vecs, m=8, ksub=3, seed=0)
    codes2 = encode_pq(vecs, books2)
    assert codes2.shape == (3, 8), codes2.shape
    assert adc(vecs[0], codes2, books2).shape == (3,), "질의 하나에 대한 거리 3개"

    print("✅ 모든 테스트 통과!")
