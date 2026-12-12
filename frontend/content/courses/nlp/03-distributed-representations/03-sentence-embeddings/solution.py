"""실습: 문장 임베딩의 풀링과 SIF, 주성분 제거, 코사인 순위 직접 구현하기

1. mean_pool(vectors) -> np.ndarray (d,)
   - (n, d) 토큰 벡터의 평균. n=0 이면 0 벡터.
2. sif_weights(counts, total, a=1e-3) -> np.ndarray
   - p(w) = counts / total, weight = a / (a + p(w)).
3. pool_sif(vectors, weights) -> np.ndarray (d,)
   - 가중 평균. weights 의 합으로 나눕니다.
4. first_directions(matrix, n=1) -> np.ndarray (n, d)
   - matrix (N, d) 의 SVD 에서 오른쪽 특이벡터 Vt 의 앞 n개.
5. remove_components(matrix, directions) -> np.ndarray (N, d)
   - 각 방향 d 에 대해 X -= (X·d) d 를 적용합니다.
6. cosine_rank(query, matrix, k=3) -> (order, scores)
   - query (d,), matrix (N, d). 행을 L2 정규화하고 query 도 정규화해 내적.
   - scores 는 (N,), order 는 점수 내림차순 상위 k개의 인덱스 배열.
"""

import numpy as np


def mean_pool(vectors):
    vectors = np.asarray(vectors, dtype=float)
    if vectors.ndim != 2:
        raise ValueError("vectors 는 (토큰 수, 차원) 2차원 배열이어야 합니다")
    if len(vectors) == 0:
        return np.zeros(vectors.shape[1])
    return vectors.mean(axis=0)


def sif_weights(counts, total, a=1e-3):
    p = np.asarray(counts, dtype=float) / float(total)
    return a / (a + p)


def pool_sif(vectors, weights):
    vectors = np.asarray(vectors, dtype=float)
    weights = np.asarray(weights, dtype=float)
    return (vectors * weights[:, None]).sum(axis=0) / weights.sum()


def first_directions(matrix, n=1):
    matrix = np.asarray(matrix, dtype=float)
    _, _, Vt = np.linalg.svd(matrix, full_matrices=False)
    return Vt[:n]


def remove_components(matrix, directions):
    out = np.asarray(matrix, dtype=float).copy()
    for d in np.asarray(directions, dtype=float):
        out -= np.outer(out @ d, d)
    return out


def cosine_rank(query, matrix, k=3):
    q = np.asarray(query, dtype=float)
    q = q / max(np.linalg.norm(q), 1e-12)
    M = np.asarray(matrix, dtype=float)
    M = M / np.clip(np.linalg.norm(M, axis=1, keepdims=True), 1e-12, None)
    scores = M @ q
    order = np.argsort(-scores, kind="stable")[:k]
    return order, scores


if __name__ == "__main__":
    X = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.8, 0.2, 0.0]])
    print("mean:", mean_pool(X))
    print("sif :", sif_weights([100, 10, 1], 111))
    print("rank:", cosine_rank([1.0, 0.0, 0.0], X, 2))

# ------------------------------------------------------------------ 자가 채점
_v = np.array([[1.0, 0.0], [3.0, 0.0]])
assert np.allclose(mean_pool(_v), [2.0, 0.0]), "mean_pool: 열별 평균을 구하세요"
assert np.allclose(mean_pool(np.zeros((0, 3))), np.zeros(3)), "mean_pool: 토큰이 없으면 0 벡터"
assert mean_pool(np.array([[1.0, 2.0, 3.0]])).shape == (3,), "mean_pool: (d,) 모양이어야 합니다"

_w = sif_weights([1000, 10, 1], 1011)
assert _w.shape == (3,) and np.all(_w > 0), "sif_weights: 모든 가중치는 양수입니다"
assert np.isclose(_w[0], 1e-3 / (1e-3 + 1000 / 1011)), "sif_weights: a/(a+p(w)) 공식을 확인하세요"
assert _w[0] < _w[1] < _w[2], "sif_weights: 흔한 단어의 가중치가 더 작아야 합니다"
assert np.allclose(sif_weights([1, 1], 2), np.full(2, 1e-3 / (1e-3 + 0.5))), "sif_weights: 같은 빈도는 같은 가중치"

_p = pool_sif(np.array([[1.0, 0.0], [0.0, 2.0]]), np.array([1.0, 3.0]))
assert np.allclose(_p, [0.25, 1.5]), "pool_sif: 가중 평균 = Σ w_i v_i / Σ w_i"
assert np.allclose(pool_sif(np.array([[1.0, 2.0]]), np.array([5.0])), [1.0, 2.0]), "pool_sif: 가중치가 하나면 그 벡터"

_M = np.array([[2.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 1.0]])
_dirs = first_directions(_M, 1)
assert _dirs.shape == (1, 3), "first_directions: (n, d) 모양"
assert np.isclose(np.linalg.norm(_dirs[0]), 1.0), "first_directions: 특이벡터는 단위 벡터"
_R = remove_components(_M, _dirs)
assert _R.shape == _M.shape, "remove_components: 모양이 유지되어야 합니다"
assert np.allclose(_R @ _dirs[0], 0.0, atol=1e-9), "remove_components: 제거한 방향의 투영이 0 이어야 합니다"
_keep = np.array([0.0, 0.0, 1.0])
assert np.isclose(np.linalg.norm(_R @ _keep), 1.0), "remove_components: 직교하는 성분은 보존됩니다"
_dirs2 = first_directions(_M, 2)
assert np.allclose(_dirs2 @ _dirs2.T, np.eye(2)), "first_directions: 앞 n개 특이벡터는 서로 직교"

_q = np.array([1.0, 0.0])
_order, _scores = cosine_rank(_q, np.array([[1.0, 0.0], [0.0, 1.0], [2.0, 0.0]]), 2)
assert _scores.shape == (3,), "cosine_rank: 모든 문서의 점수를 반환"
assert list(_order) == [0, 2] and np.isclose(_scores[0], _scores[2]), "cosine_rank: 코사인은 벡터 크기에 영향받지 않습니다. 동점이면 안정적인 순서"
_order, _scores = cosine_rank(np.array([1.0, 1.0]), np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, -1.0]]), 3)
assert set(_order[:2]) == {0, 1} and _order[2] == 2, "cosine_rank: 같은 방향이 반대 방향보다 위"
print("✅ 모든 테스트 통과!")
