"""실습: FAISS IndexFlat을 닮은 최소 인덱스와 팩토리 선택

1. MiniFlatIndex(dim, metric="ip")
   - add(vectors, ids=None) -> list[int|str]
     vectors 는 (n, dim) float32. ids 가 없으면 0부터 순차 ID.
     추가한 ID 리스트를 돌려준다.
   - search(query, k=3) -> (scores, ids)
     query 는 (dim,) 또는 (1, dim). 점수는 (질의 수, k) float32,
     ID는 (질의 수, k) int64. 결과가 k보다 적으면 score는 -inf(IP) 또는
     +inf(L2), ID는 -1로 채운다.
     IP는 내적 내림차순, L2는 제곱 거리 오름차순.
   - remove(ids) -> int  (지운 개수)
   - len(index) -> 남은 벡터 수

2. suggest_factory(n, dim, memory_budget_gb) -> str
   - n <= 100_000 이면 "Flat"
   - HNSW 예상 메모리 = (n*dim*4 + n*32*4) * 1.3 / 1e9
     예산 이하면 "HNSW32"
   - 그 밖에는 "IVF4096,PQ48"

힌트: np.vstack, np.argsort, np.full 을 사용합니다.
"""

import numpy as np


class MiniFlatIndex:
    def __init__(self, dim: int, metric: str = "ip"):
        if metric not in ("ip", "l2"):
            raise ValueError("metric 은 'ip' 또는 'l2' 여야 합니다")
        self.dim = dim
        self.metric = metric
        self.vectors = np.zeros((0, dim), dtype=np.float32)
        self.ids: list = []

    def add(self, vectors, ids=None) -> list:
        # TODO: 모양 검증, ID 기본값, 벡터/ID 누적
        return []

    def search(self, query, k: int = 3):
        # TODO: 메트릭별 점수 계산 → 정렬 → k개 채우기(-1 패딩)
        return np.zeros((1, k), dtype=np.float32), np.full((1, k), -1, dtype=np.int64)

    def remove(self, ids) -> int:
        # TODO: 해당 ID를 가진 벡터를 제거하고 개수를 반환
        return 0

    def __len__(self) -> int:
        return len(self.ids)


def suggest_factory(n: int, dim: int, memory_budget_gb: float) -> str:
    # TODO: 규모와 메모리 예산으로 팩토리 문자열 선택
    return "Flat"


if __name__ == "__main__":
    idx = MiniFlatIndex(2)
    idx.add(np.array([[1.0, 0.0], [0.0, 1.0]]))
    print("IDs:", idx.ids)
    print("검색:", idx.search(np.array([1.0, 0.0])))

    # ------------------------------------------------------------------ 자가 채점
    X = np.array([[1.0, 0.0], [0.0, 1.0], [0.5, 0.2]], dtype=np.float32)
    q = np.array([1.0, 0.0], dtype=np.float32)

    ip = MiniFlatIndex(2, metric="ip")
    got_ids = ip.add(X, ids=["a", "b", "c"])
    assert got_ids == ["a", "b", "c"], f"추가한 ID 를 그대로 돌려줘야 합니다: {got_ids}"
    assert len(ip) == 3, "추가 후 길이가 3 이어야 합니다"
    scores, ids = ip.search(q, k=2)
    assert ids.shape == (1, 2) and scores.shape == (1, 2), f"shape 은 (1, k): {ids.shape}"
    assert ids[0].tolist() == ["a", "c"], f"IP 는 내적이 큰 순서: {ids.tolist()}"
    assert np.isclose(scores[0, 0], 1.0) and np.isclose(scores[0, 1], 0.5), f"IP 점수: {scores}"

    l2 = MiniFlatIndex(2, metric="l2")
    l2.add(X)
    assert l2.ids == [0, 1, 2], f"ID 생략 시 0부터 순차: {l2.ids}"
    dist, ids2 = l2.search(q, k=2)
    assert ids2[0].tolist() == [0, 2], f"L2 는 거리가 작은 순서: {ids2.tolist()}"
    assert np.isclose(dist[0, 1], 0.29), f"0.5,0.2 의 제곱 거리는 0.29: {dist}"

    pad_scores, pad_ids = ip.search(q, k=5)
    assert pad_ids[0, 3:].tolist() == [-1, -1], f"부족한 ID 는 -1: {pad_ids.tolist()}"
    assert np.all(np.isneginf(pad_scores[0, 3:])), "IP 부족분 점수는 -inf"

    assert ip.remove(["b"]) == 1, "b 한 건을 지워야 합니다"
    assert len(ip) == 2 and ip.ids == ["a", "c"], f"남은 ID: {ip.ids}"
    assert ip.remove(["없는-ID"]) == 0, "없는 ID 는 0건"

    empty = MiniFlatIndex(2)
    _, empty_ids = empty.search(q, k=3)
    assert empty_ids.tolist() == [[-1, -1, -1]], "빈 인덱스는 전부 -1"

    assert suggest_factory(50_000, 384, 0.1) == "Flat", "10만 이하는 Flat"
    assert suggest_factory(1_000_000, 384, 3.0) == "HNSW32", "예산 안이면 HNSW32"
    assert suggest_factory(1_000_000, 384, 1.0) == "IVF4096,PQ48", "예산 초과면 IVF+PQ"

    print("✅ 모든 테스트 통과!")
