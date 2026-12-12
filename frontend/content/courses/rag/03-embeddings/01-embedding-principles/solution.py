"""실습: L2 정규화, 평균 풀링, InfoNCE 손실, top-k 검색

1. l2_normalize(vectors)
   (n, d) 배열의 각 행을 L2 노름으로 나눕니다. 노름이 0인 행은 0으로 둡니다(0으로 나누지 않음).
   반환은 float 배열, 입력 모양 유지.

2. mean_pool(token_vectors, mask)
   (t, d) 토큰 벡터와 (t,) 마스크를 받아 (d,) 문장 벡터를 돌려줍니다.
   - mask 가 1인 토큰만 더해 mask 합으로 나눕니다(패딩 제외).
   - mask 합이 0이면 영벡터를 돌려줍니다.

3. info_nce_loss(query_vecs, doc_vecs, temperature=0.07)
   (n, d) 질의·문서 배열을 각각 행 단위 L2 정규화한 뒤, i번째 질의의 양성을
   i번째 문서로 두는 대각 InfoNCE 손실을 돌려줍니다(float).
   - logits = Q @ D.T / temperature
   - loss = mean_i( logsumexp(logits[i]) - logits[i, i] )
   - 지수 폭주를 막기 위해 최댓값을 빼는 안정적인 logsumexp 를 쓰세요.

4. top_k(query_vec, doc_vecs, k=5)
   질의와 문서를 L2 정규화하고 내적 점수가 큰 순서대로 문서 인덱스를 최대 k개 돌려줍니다.
   점수가 같으면 인덱스가 작은 쪽이 앞입니다.
"""

import numpy as np
from hublab import embed


def l2_normalize(vectors):
    vectors = np.asarray(vectors, dtype=float)
    if vectors.ndim == 1:
        norm = np.linalg.norm(vectors)
        return vectors / norm if norm else vectors
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return np.divide(vectors, norms, out=np.zeros_like(vectors), where=norms != 0)


def mean_pool(token_vectors, mask):
    tokens = np.asarray(token_vectors, dtype=float)
    mask = np.asarray(mask, dtype=float)
    total = mask.sum()
    if total == 0:
        return np.zeros(tokens.shape[1])
    return (tokens * mask[:, None]).sum(axis=0) / total


def info_nce_loss(query_vecs, doc_vecs, temperature: float = 0.07) -> float:
    Q = l2_normalize(np.asarray(query_vecs, dtype=float))
    D = l2_normalize(np.asarray(doc_vecs, dtype=float))
    logits = Q @ D.T / temperature
    shifted = logits - logits.max(axis=1, keepdims=True)
    logsumexp = np.log(np.exp(shifted).sum(axis=1)) + logits.max(axis=1)
    n = logits.shape[0]
    return float(np.mean(logsumexp - logits[np.arange(n), np.arange(n)]))


def top_k(query_vec, doc_vecs, k: int = 5) -> list[int]:
    q = l2_normalize(np.asarray(query_vec, dtype=float))
    docs = l2_normalize(np.asarray(doc_vecs, dtype=float))
    scores = docs @ q
    return [int(i) for i in np.argsort(-scores, kind="stable")[:k]]


if __name__ == "__main__":
    docs = embed.encode(["반품은 7일 이내입니다.", "배송비는 6,000원입니다."], backend="hash")
    q = embed.encode("반품 기간", kind="query", backend="hash")[0]
    print("top-k:", top_k(q, docs, k=2))

    # ------------------------------------------------------------------ 자가 채점
    # 1) 정규화
    v = l2_normalize(np.array([[3.0, 4.0], [0.0, 0.0], [-1.0, 0.0]]))
    assert np.allclose(np.linalg.norm(v, axis=1), [1.0, 0.0, 1.0]), f"각 행의 노름: {np.linalg.norm(v, axis=1)}"
    assert np.allclose(v[0], [0.6, 0.8]) and np.allclose(v[1], [0.0, 0.0]), "정규화 값과 영벡터 처리"
    assert l2_normalize(np.array([[2.0, 0.0]])).shape == (1, 2), "입력 모양을 유지합니다"

    # 2) 평균 풀링
    tokens = np.array([[1.0, 0.0], [0.0, 1.0], [9.0, 9.0]])
    pooled = mean_pool(tokens, np.array([1, 1, 0]))
    assert np.allclose(pooled, [0.5, 0.5]), f"패딩을 빼고 평균: {pooled}"
    assert np.allclose(mean_pool(tokens, np.array([0, 0, 0])), [0.0, 0.0]), "마스크 합이 0이면 영벡터"
    assert np.allclose(mean_pool(tokens, np.array([0, 0, 1])), [9.0, 9.0]), "한 토큰만 남으면 그 토큰"

    # 3) InfoNCE
    eye = np.eye(3)
    aligned = info_nce_loss(eye, eye, temperature=0.1)
    permuted = info_nce_loss(eye, eye[::-1], temperature=0.1)
    assert aligned < permuted, f"양성이 대각일 때 손실이 더 낮아야 합니다: {aligned} vs {permuted}"
    assert info_nce_loss(eye, eye, temperature=0.05) < info_nce_loss(eye, eye, temperature=1.0), (
        "온도가 낮을수록 정답과 오답의 차이를 크게 벌려 손실이 낮아집니다"
    )
    q2 = np.array([[2.0, 0.0], [0.0, 3.0]])
    d2 = np.array([[1.0, 0.0], [0.0, 1.0]])
    assert abs(info_nce_loss(q2, d2, 0.1) - info_nce_loss(np.eye(2), np.eye(2), 0.1)) < 1e-9, "정규화 후 같은 방향이면 스케일은 손실에 영향이 없습니다"

    # 4) top-k
    docs = np.array([[1.0, 0.0], [0.8, 0.6], [0.0, 1.0]])
    q = np.array([1.0, 0.0])
    assert top_k(q, docs, k=3) == [0, 1, 2], f"점수 순서: {top_k(q, docs, k=3)}"
    assert top_k(q, docs, k=1) == [0], "k 를 지킵니다"
    assert top_k(q, docs, k=99) == [0, 1, 2], "k 가 문서 수보다 크면 있는 만큼만"
    assert top_k(np.array([0.0, 0.0]), docs, k=2) == [0, 1], "영 질의는 모든 점수가 0이므로 인덱스 순서"

    # 실제 해시 임베딩에서도 순위가 맞는지
    vecs = embed.encode(["반품은 7일 이내입니다.", "배송비는 6,000원입니다."], backend="hash")
    qv = embed.encode("반품 기간", kind="query", backend="hash")[0]
    hits = top_k(qv, vecs, k=1)
    assert hits == [0], f"반품 질의에는 반품 문서가 1위여야 합니다: {hits}"

    print("✅ 모든 테스트 통과!")
