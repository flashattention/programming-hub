"""실습: BM25 검색 점수와 LDA 토픽 모델 직접 구현하기

documents.txt 는 고객 문의 12건을 공백으로 토큰화한 것입니다(배송·환불·결제 각 4건).

1. bm25_scores(query, docs, k1=1.5, b=0.75) -> np.ndarray (문서 수,)
   - query: 토큰 리스트, docs: 토큰 리스트의 리스트
   - 점수 = Σ_t IDF(t) · f(t,d)(k1+1) / (f(t,d) + k1(1 - b + b·|d|/avgdl))
   - IDF(t) = log(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
   - 문서에 없는 질의 단어는 건너뜁니다.
2. lda_gibbs(docs, K, alpha=0.1, beta=0.01, iterations=400, seed=0) -> (phi, theta)
   - 붕괴 깁스 샘플링으로 단어별 주제를 갱신합니다.
   - 초기 배정은 np.random.default_rng(seed) 로 무작위입니다.
   - 갱신식: P(z_i=k) ∝ (n_dk + alpha) · (n_kw + beta) / (n_k + beta·V)
   - 반환: phi (K, V) = (n_kw + beta) / (n_k + beta·V)
           theta (D, K) = (n_dk + alpha) / (n_d + K·alpha)
3. top_terms(phi, vocab, n=5) -> list[list[str]]
   - 주제마다 phi 값이 큰 단어 n개를 내림차순으로 반환합니다.
"""

from pathlib import Path

import numpy as np

DOCS = [line.split() for line in (Path(__file__).parent / "documents.txt").read_text(encoding="utf-8").strip().split("\n")]
VOCAB = sorted({w for d in DOCS for w in d})
W2I = {w: i for i, w in enumerate(VOCAB)}
V = len(VOCAB)


def bm25_scores(query, docs, k1=1.5, b=0.75):
    N = len(docs)
    avgdl = sum(len(d) for d in docs) / N
    scores = np.zeros(N)
    for t in query:
        df = sum(t in d for d in docs)
        if df == 0:
            continue
        idf = np.log(1 + (N - df + 0.5) / (df + 0.5))
        for i, d in enumerate(docs):
            f = d.count(t)
            if f == 0:
                continue
            denom = f + k1 * (1 - b + b * len(d) / avgdl)
            scores[i] += idf * f * (k1 + 1) / denom
    return scores


def lda_gibbs(docs, K, alpha=0.1, beta=0.01, iterations=400, seed=0):
    rng = np.random.default_rng(seed)
    n_dk = np.zeros((len(docs), K))
    n_kw = np.zeros((K, V))
    n_k = np.zeros(K)
    z = [[int(rng.integers(K)) for _ in doc] for doc in docs]
    for d, doc in enumerate(docs):
        for i, w in enumerate(doc):
            k = z[d][i]
            wi = W2I[w]
            n_dk[d, k] += 1
            n_kw[k, wi] += 1
            n_k[k] += 1
    for _ in range(iterations):
        for d, doc in enumerate(docs):
            for i, w in enumerate(doc):
                wi = W2I[w]
                k = z[d][i]
                n_dk[d, k] -= 1
                n_kw[k, wi] -= 1
                n_k[k] -= 1
                p = (n_dk[d] + alpha) * (n_kw[:, wi] + beta) / (n_k + beta * V)
                k = int(rng.choice(K, p=p / p.sum()))
                z[d][i] = k
                n_dk[d, k] += 1
                n_kw[k, wi] += 1
                n_k[k] += 1
    phi = (n_kw + beta) / (n_k[:, None] + beta * V)
    theta = (n_dk + alpha) / (n_dk.sum(axis=1, keepdims=True) + K * alpha)
    return phi, theta


def top_terms(phi, vocab, n=5):
    return [[vocab[j] for j in np.argsort(-phi[k])[:n]] for k in range(len(phi))]


if __name__ == "__main__":
    scores = bm25_scores(["환불", "금액"], DOCS)
    print("BM25 상위 문서:", [(int(i + 1), round(float(scores[i]), 3)) for i in np.argsort(-scores)[:3]])
    phi, theta = lda_gibbs(DOCS, K=3)
    for k, words in enumerate(top_terms(phi, VOCAB, 5)):
        print(f"주제 {k}: {words}")
    print("문서 1 주제 비율:", np.round(theta[0], 3))

# ------------------------------------------------------------------ 자가 채점
_toy_docs = [["a", "b"], ["a", "c"], ["d", "d", "d"]]
_s = bm25_scores(["a"], _toy_docs)
assert _s.shape == (3,), "bm25_scores: 문서 수만큼 점수를 반환해야 합니다"
assert _s[0] > 0 and _s[1] > 0 and _s[2] == 0, "bm25_scores: 질의 단어가 없는 문서는 0 점입니다"
assert abs(_s[0] - _s[1]) < 1e-9, "bm25_scores: 같은 빈도·같은 길이의 문서는 같은 점수여야 합니다"
_idf_a = np.log(1 + (3 - 2 + 0.5) / (2 + 0.5))
assert np.isclose(_s[0], _idf_a * 1 * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * 2 / (7 / 3)))), "bm25_scores: IDF 와 포화·길이 정규화 항을 확인하세요"
_s2 = bm25_scores(["a"], [["a"], ["a"] + ["x"] * 20])
assert _s2[0] > _s2[1], "bm25_scores: 같은 빈도라면 짧은 문서의 점수가 더 높아야 합니다(길이 정규화)"
_s3 = bm25_scores(["a", "b"], [["a", "b"], ["a", "c"], ["d"]])
assert _s3[0] > _s3[1] > _s3[2], "bm25_scores: 질의 단어를 더 많이 포함한 문서가 높아야 합니다"

_phi, _theta = lda_gibbs(DOCS, K=3, iterations=400, seed=0)
assert _phi.shape == (3, len(VOCAB)) and _theta.shape == (12, 3), "lda_gibbs: phi 는 (K, V), theta 는 (D, K) 모양입니다"
assert np.allclose(_phi.sum(axis=1), 1.0), "lda_gibbs: phi 의 각 행(주제) 합은 1 이어야 합니다"
assert np.allclose(_theta.sum(axis=1), 1.0), "lda_gibbs: theta 의 각 행(문서) 합은 1 이어야 합니다"
assert np.all(_phi > 0), "lda_gibbs: beta 스무딩 덕분에 phi 는 0 보다 커야 합니다"
_words = top_terms(_phi, VOCAB, 5)
assert len(_words) == 3 and all(len(w) == 5 for w in _words), "top_terms: 주제마다 n개 단어를 반환하세요"
for k, w in enumerate(_words):
    vals = [_phi[k, W2I[x]] for x in w]
    assert vals == sorted(vals, reverse=True), f"top_terms: 주제 {k} 의 단어가 phi 내림차순이 아닙니다"
_topic_sets = [set(w) for w in _words]
assert any({"택배", "배송", "도착"} & s for s in _topic_sets), "lda_gibbs: 배송 주제가 나오지 않았습니다. 반복·스무딩·갱신식을 확인하세요"
assert any({"환불", "반품"} & s for s in _topic_sets), "lda_gibbs: 환불 주제가 나오지 않았습니다"
assert any({"결제", "카드", "승인"} & s for s in _topic_sets), "lda_gibbs: 결제 주제가 나오지 않았습니다"

# 문서별 최대 주제가 같은 도메인 문서끼리 같아야 합니다.
_major = [int(np.argmax(row)) for row in _theta]
assert len(set(_major)) == 3, f"lda_gibbs: 세 주제가 서로 달라야 합니다. 현재 {_major}"
assert len(set(_major[:4])) == 1 and len(set(_major[4:8])) == 1 and len(set(_major[8:])) == 1, f"lda_gibbs: 같은 도메인 문서가 같은 주제로 묶여야 합니다. 현재 {_major}"
_p2, _t2 = lda_gibbs(DOCS, K=3, iterations=400, seed=0)
assert np.allclose(_p2, _phi) and np.allclose(_t2, _theta), "lda_gibbs: 같은 seed 면 결과가 재현되어야 합니다"
print("✅ 모든 테스트 통과!")
