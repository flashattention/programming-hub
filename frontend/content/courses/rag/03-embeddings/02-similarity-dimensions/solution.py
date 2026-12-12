"""실습: 차원 절단, int8 양자화, 바이너리 코드, recall@k

1. truncate_and_normalize(vec, dim)
   vec 의 앞 dim 개를 잘라 L2 정규화해 돌려줍니다.
   - dim 이 0 이하이면 ValueError
   - dim 이 벡터 길이 이상이면 전체를 정규화
   - 노름이 0이면 0 벡터를 그대로

2. quantize_int8(vec) → (codes, scale)
   대칭 스칼라 양자화.
   - scale = max(|vec|) / 127. 최댓값이 0이면 scale=1.0
   - codes = clip(round(vec / scale), -127, 127) 를 int8 로
   - scale 은 float 로 돌려줍니다.

3. dequantize_int8(codes, scale)
   codes.astype(float32) * scale

4. binary_code(vec)
   각 원소가 0보다 크면 1, 아니면 0인 uint8 배열.

5. hamming_distance(a, b)
   두 0/1 배열에서 값이 다른 위치의 개수(int).

6. recall_at_k(ranked_ids, relevant_ids, k)
   ranked_ids 앞 k개와 relevant_ids 의 교집합 크기를 relevant_ids 크기로 나눈 값(float).
   relevant_ids 가 비면 0.0.
"""

import numpy as np
from hublab import embed


def truncate_and_normalize(vec, dim: int):
    if dim <= 0:
        raise ValueError("dim 은 1 이상이어야 합니다")
    cut = np.asarray(vec, dtype=float)[:dim]
    norm = np.linalg.norm(cut)
    return cut / norm if norm else cut


def quantize_int8(vec):
    vec = np.asarray(vec, dtype=np.float32)
    scale = float(np.max(np.abs(vec)) / 127.0)
    if scale == 0:
        return np.zeros(len(vec), dtype=np.int8), 1.0
    codes = np.clip(np.round(vec / scale), -127, 127).astype(np.int8)
    return codes, scale


def dequantize_int8(codes, scale: float):
    return np.asarray(codes, dtype=np.float32) * np.float32(scale)


def binary_code(vec):
    return (np.asarray(vec) > 0).astype(np.uint8)


def hamming_distance(a, b) -> int:
    return int(np.count_nonzero(np.asarray(a) != np.asarray(b)))


def recall_at_k(ranked_ids, relevant_ids, k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0
    return len(set(list(ranked_ids)[:k]) & relevant) / len(relevant)


if __name__ == "__main__":
    docs = embed.encode(["반품은 7일 이내입니다.", "배송비는 6,000원입니다."], backend="hash")
    query = embed.encode("반품 기간", kind="query", backend="hash")[0]
    codes, scale = quantize_int8(docs[0])
    print("양자화 복원 오차:", float(np.max(np.abs(dequantize_int8(codes, scale) - docs[0]))))
    print("recall@1:", recall_at_k([0, 1], [0], 1))

    # ------------------------------------------------------------------ 자가 채점
    # 1) 절단·재정규화
    v = truncate_and_normalize(np.array([3.0, 4.0, 12.0]), 2)
    assert np.allclose(v, [0.6, 0.8]), f"앞 2차원을 자르고 정규화: {v}"
    assert np.allclose(truncate_and_normalize(np.array([3.0, 4.0]), 99), [0.6, 0.8]), "dim 이 길이 이상이면 전체 정규화"
    assert np.allclose(truncate_and_normalize(np.array([0.0, 0.0]), 2), [0.0, 0.0]), "영벡터는 그대로"
    try:
        truncate_and_normalize(np.array([1.0, 2.0]), 0)
    except ValueError:
        pass
    else:
        raise AssertionError("dim 이 0 이하이면 ValueError 를 일으켜야 합니다")

    # 2) int8 양자화
    vec = np.array([0.0, 1.0, -0.5, 0.25], dtype=np.float32)
    codes, scale = quantize_int8(vec)
    assert codes.dtype == np.int8, f"코드는 int8: {codes.dtype}"
    assert codes.max() == 127 and codes.min() == -64, f"scale 에 맞춰 반올림·클리핑: {codes}"
    restored = dequantize_int8(codes, scale)
    assert np.max(np.abs(restored - vec)) <= scale, f"복원 오차가 scale 이하여야 합니다: {np.max(np.abs(restored - vec))}"
    z, zs = quantize_int8(np.zeros(3, dtype=np.float32))
    assert np.all(z == 0) and zs == 1.0, "영벡터의 scale 은 1.0, 코드는 0"

    # 3) 바이너리와 해밍
    bits = binary_code(np.array([1.0, -2.0, 0.0, 3.0]))
    assert bits.dtype == np.uint8 and np.array_equal(bits, [1, 0, 0, 1]), f"0보다 크면 1: {bits}"
    assert hamming_distance(np.array([1, 0, 1, 1]), np.array([1, 1, 0, 1])) == 2, "다른 위치 2개"
    assert hamming_distance(bits, bits) == 0, "같은 코드의 해밍 거리는 0"

    # 4) recall@k
    ranked = [0, 1, 2, 3, 4]
    relevant = [1, 3, 9]
    assert abs(recall_at_k(ranked, relevant, 4) - 2 / 3) < 1e-9, "top-4 에 1,3 이 있으므로 2/3"
    assert recall_at_k(ranked, relevant, 1) == 0.0, "top-1 에는 정답이 없다"
    assert recall_at_k(ranked, [], 3) == 0.0, "정답이 없으면 0.0"
    assert recall_at_k(ranked, [0, 1], 99) == 1.0, "k 가 커도 정답을 모두 포함하면 1.0"

    # 실제 임베딩에서 int8 복원 후 top-1이 유지되는지 (아주 작은 예)
    docs = embed.encode(
        ["반품은 7일 이내에 신청할 수 있습니다.", "배송비는 왕복 6,000원입니다.", "교환은 14일 이내입니다."],
        backend="hash",
    )
    q = embed.encode("반품 기간", kind="query", backend="hash")[0]
    exact = int(np.argmax(docs @ q))
    qc, qs = quantize_int8(q)
    dc = [quantize_int8(d) for d in docs]
    approx = int(np.argmax([dequantize_int8(c, s) @ dequantize_int8(qc, qs) for c, s in dc]))
    assert approx == exact == 0, f"int8 복원 후에도 반품 문서가 1위여야 합니다: exact={exact}, approx={approx}"

    print("✅ 모든 테스트 통과!")
