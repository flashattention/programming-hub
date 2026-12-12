"""실습: 브루트포스 top-k, recall@k, 랜덤 하이퍼플레인 LSH 검색

1. bruteforce_topk(query, vectors, k=10)
   정규화된 (n, d) 벡터와 (d,) 질의의 내적을 점수로 삼아
   큰 순서대로 최대 k개 인덱스를 돌려줍니다. 동점이면 인덱스가 작은 쪽이 앞입니다.

2. recall_at_k(approx_ids, exact_ids, k)
   ANN top-k 와 정확 top-k 의 교집합 크기를 k 로 나눈 float.
   k 가 0 이하이면 0.0.

3. hamming(a, b)
   두 정수 해시 코드에서 비트가 다른 위치의 개수.

4. lsh_search(query, vectors, planes, k=10)
   랜덤 하이퍼플레인 LSH.
   - code(v) = sum(2^i for i, plane in enumerate(planes) if v @ plane > 0)
   - 질의 코드와 같은 버킷의 벡터만 후보로 삼습니다.
   - 후보를 내적 큰 순서대로 정렬해 최대 k개 인덱스를 돌려줍니다.
   - 후보가 없으면 [], 후보가 k보다 적으면 있는 만큼만 돌려줍니다.
   - 버킷을 채우기 위해 다른 버킷을 보지 않습니다(recall 손실을 그대로 드러냅니다).
"""

import numpy as np
from hublab import embed


def bruteforce_topk(query, vectors, k: int = 10) -> list[int]:
    scores = np.asarray(vectors) @ np.asarray(query)
    return [int(i) for i in np.argsort(-scores, kind="stable")[:k]]


def recall_at_k(approx_ids, exact_ids, k: int) -> float:
    if k <= 0:
        return 0.0
    return len(set(list(approx_ids)[:k]) & set(list(exact_ids)[:k])) / k


def hamming(a: int, b: int) -> int:
    return int(a ^ b).bit_count()


def _codes(vectors, planes):
    bits = (np.asarray(vectors) @ np.asarray(planes).T) > 0
    return (bits * (1 << np.arange(np.asarray(planes).shape[0]))).sum(axis=1).astype(np.int64)


def lsh_search(query, vectors, planes, k: int = 10) -> list[int]:
    if k <= 0:
        return []
    qcode = int(_codes(np.asarray(query)[None, :], planes)[0])
    codes = _codes(vectors, planes)
    candidates = [i for i, c in enumerate(codes) if int(c) == qcode]
    if not candidates:
        return []
    scores = np.asarray(vectors)[candidates] @ np.asarray(query)
    order = np.argsort(-scores, kind="stable")[:k]
    return [int(candidates[i]) for i in order]


def mock_encode(texts, kind: str = "passage"):
    return embed.encode(texts, kind=kind, backend="hash")


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    v = rng.normal(size=(20, 4))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    q = v[0]
    print("exact:", bruteforce_topk(q, v, 3))
    print("recall:", recall_at_k([0, 2, 3], [0, 1, 2], 3))

    # ------------------------------------------------------------------ 자가 채점
    # 1) 브루트포스
    vectors = np.array([[1.0, 0.0], [0.8, 0.6], [0.0, 1.0], [-1.0, 0.0]])
    q = np.array([1.0, 0.0])
    assert bruteforce_topk(q, vectors, 3) == [0, 1, 2], f"점수 순서: {bruteforce_topk(q, vectors, 3)}"
    assert bruteforce_topk(q, vectors, 1) == [0], "k 를 지킵니다"
    assert bruteforce_topk(q, vectors, 99) == [0, 1, 2, 3], "k 가 문서 수보다 크면 있는 만큼"
    assert bruteforce_topk(np.array([0.0, 0.0]), vectors, 2) == [0, 1], "모든 점수가 0이면 인덱스 순"

    # 2) recall@k
    assert recall_at_k([0, 2, 3], [0, 1, 2], 3) == 2 / 3, "교집합 {0,2} / 3"
    assert recall_at_k([0, 1, 2], [0, 1, 2], 3) == 1.0, "완벽한 ANN"
    assert recall_at_k([3, 4], [0, 1], 2) == 0.0, "하나도 못 맞히면 0"
    assert recall_at_k([0], [0], 0) == 0.0, "k 가 0이면 0.0"
    assert recall_at_k([0, 1], [0], 2) == 0.5, "분모는 k"

    # 3) 해밍
    assert hamming(0b1011, 0b1001) == 1, "1비트 차이"
    assert hamming(0, 0b1111) == 4, "4비트 차이"
    assert hamming(7, 7) == 0, "같으면 0"

    # 4) LSH — 축 정렬 초평면으로 결정적인 버킷을 만든다
    planes = np.array([[1.0, 0.0], [0.0, 1.0]])
    vectors = np.array([
        [1.0, 0.0],    # code 10 (2)
        [0.9, 0.0],    # code 10 (2)
        [-1.0, 0.0],   # code 00 (0)
        [0.0, 1.0],    # code 01 (1)
    ])
    q = np.array([1.0, 0.0])
    assert lsh_search(q, vectors, planes, 5) == [0, 1], f"같은 버킷 0,1 만: {lsh_search(q, vectors, planes, 5)}"
    assert lsh_search(q, vectors, planes, 1) == [0], "k 를 지킵니다"
    assert lsh_search(np.array([-1.0, 0.0]), vectors, planes, 5) == [2], "다른 버킷"
    empty = lsh_search(np.array([1.0, 1.0]), vectors, planes, 5)
    assert empty == [], f"해당 버킷이 비면 빈 리스트(다른 버킷을 보지 않음): {empty}"

    # 실제 임베딩에서도 같은 버킷 후보만 반환하는지
    texts = ["반품은 7일 이내입니다.", "배송비는 6,000원입니다.", "환불은 3일 이내입니다."]
    vecs = mock_encode(texts)
    planes2 = np.random.default_rng(3).normal(size=(4, vecs.shape[1]))
    hits = lsh_search(vecs[0], vecs, planes2, k=10)
    assert isinstance(hits, list) and len(hits) <= len(texts) and 0 in hits, hits

    print("✅ 모든 테스트 통과!")
