"""실습: GloVe와 fastText 서브워드, 임베딩 평가 직접 구현하기

corpus.txt 는 고객 문의 288문장(어휘 39개)입니다.

1. build_cooccurrence(sentences, window=2) -> (cooc, vocab)
   - vocab 은 정렬된 단어 목록, cooc 은 (V, V) 배열.
   - 중심 i 의 창 안에 있는 j != i 마다 cooc[중심, 문맥] += 1.
   - 창이 대칭이면 cooc 은 대칭 행렬이 됩니다.
2. glove_train(cooc, dim=20, epochs=200, lr=0.05, x_max=100.0, alpha=0.75, seed=0)
   -> (W, C, b, c, losses)
   - 0 이 아닌 (i, j, X_ij)만 사용합니다. log_x = log(X_ij).
   - f = min(1, (X_ij / x_max) ** alpha)
   - err = W[i]·C[j] + b[i] + c[j] - log_x,  g = 2 * f * err
   - AdaGrad: acc += grad**2; param -= lr * grad / sqrt(acc + 1e-8)
     W[i] 는 g*C[j], C[j] 는 g*W[i], b[i] 와 c[j] 는 g 로 갱신합니다.
   - 에포크마다 Σ f * err**2 를 losses 에 기록합니다.
3. subword_ngrams(word, nmin=2, nmax=4) -> list[str]
   - f"<{word}>" 의 모든 문자 n-gram 을 n 오름차순, 시작 위치 오름차순으로.
4. hash_vector(word, nmin=2, nmax=4, buckets=2**18) -> np.ndarray
   - 각 n-gram 을 hashlib.blake2b(..., digest_size=8) 로 해시해 버킷에 더합니다.
   - 같은 단어는 항상 같은 벡터여야 합니다.
5. spearman(a, b) -> float
   - 두 배열의 순위를 매긴 뒤 피어슨 상관을 계산합니다(동점은 같은 순위로 단순화).
"""

import hashlib
from collections import Counter
from pathlib import Path

import numpy as np

CORPUS = [line.split() for line in (Path(__file__).parent / "corpus.txt").read_text(encoding="utf-8").strip().split("\n")]


def build_cooccurrence(sentences, window=2):
    vocab = sorted({w for s in sentences for w in s})
    w2i = {w: i for i, w in enumerate(vocab)}
    V = len(vocab)
    cooc = np.zeros((V, V))
    for sent in sentences:
        ids = [w2i[w] for w in sent]
        for i, center in enumerate(ids):
            for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                if i != j:
                    cooc[center, ids[j]] += 1
    return cooc, vocab


def glove_train(cooc, dim=20, epochs=200, lr=0.05, x_max=100.0, alpha=0.75, seed=0):
    V = cooc.shape[0]
    rng = np.random.default_rng(seed)
    W = rng.normal(0, 0.1, (V, dim))
    C = rng.normal(0, 0.1, (V, dim))
    b = np.zeros(V)
    c = np.zeros(V)
    gW, gC, gb, gc = np.ones_like(W), np.ones_like(C), np.ones(V), np.ones(V)
    rows, cols = np.nonzero(cooc)
    vals = cooc[rows, cols]
    logs = np.log(vals)
    weights = np.minimum(1.0, (vals / x_max) ** alpha)
    losses = []
    for _ in range(epochs):
        total = 0.0
        for i, j, log_x, f in zip(rows, cols, logs, weights):
            err = W[i] @ C[j] + b[i] + c[j] - log_x
            total += f * err * err
            g = 2.0 * f * err

            grad = g * C[j]
            gW[i] += grad * grad
            W[i] -= lr * grad / np.sqrt(gW[i] + 1e-8)

            grad = g * W[i]
            gC[j] += grad * grad
            C[j] -= lr * grad / np.sqrt(gC[j] + 1e-8)

            gb[i] += g * g
            b[i] -= lr * g / np.sqrt(gb[i] + 1e-8)
            gc[j] += g * g
            c[j] -= lr * g / np.sqrt(gc[j] + 1e-8)
        losses.append(total)
    return W, C, b, c, losses


def subword_ngrams(word, nmin=2, nmax=4):
    w = f"<{word}>"
    return [w[i:i + n] for n in range(nmin, nmax + 1) for i in range(len(w) - n + 1)]


def hash_vector(word, nmin=2, nmax=4, buckets=2 ** 18):
    vec = np.zeros(buckets, dtype=np.float32)
    for ng in subword_ngrams(word, nmin, nmax):
        h = int.from_bytes(hashlib.blake2b(ng.encode("utf-8"), digest_size=8).digest(), "little")
        vec[h % buckets] += 1.0
    return vec


def spearman(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    def ranks(x):
        order = np.argsort(x, kind="stable")
        out = np.empty(len(x), dtype=float)
        out[order] = np.arange(len(x), dtype=float)
        return out

    ra, rb = ranks(a), ranks(b)
    return float(np.corrcoef(ra, rb)[0, 1])


if __name__ == "__main__":
    cooc, vocab = build_cooccurrence(CORPUS)
    W, C, b, c, losses = glove_train(cooc)
    E = W + C
    E = E / np.clip(np.linalg.norm(E, axis=1, keepdims=True), 1e-12, None)
    print(f"어휘 {len(vocab)}개, 손실 {losses[0]:.3f} → {losses[-1]:.4f}")
    for w in ["택배", "환불", "카드", "친절"]:
        i = vocab.index(w)
        sims = E @ E[i]
        print(w, [(vocab[j], round(float(sims[j]), 3)) for j in np.argsort(-sims) if j != i][:5])

# ------------------------------------------------------------------ 자가 채점
_toy = [["a", "b", "c"], ["a", "b"]]
_cooc, _vocab = build_cooccurrence(_toy, window=1)
assert _vocab == ["a", "b", "c"], "build_cooccurrence: vocab 은 정렬된 단어 목록입니다"
assert _cooc.shape == (3, 3), "build_cooccurrence: (어휘 수, 어휘 수) 행렬입니다"
assert np.allclose(_cooc, _cooc.T), "build_cooccurrence: 대칭 창이면 동시 출현 행렬도 대칭입니다"
assert _cooc[0, 1] == 2 and _cooc[0, 2] == 0 and _cooc[1, 2] == 1, "build_cooccurrence: 창 1에서 'a'- 'b'는 2회, 'b'- 'c'는 1회이고 'a'- 'c'는 0회입니다"
assert _cooc[0, 0] == 0, "build_cooccurrence: 자기 자신은 세지 않습니다"

_cooc, _vocab = build_cooccurrence(CORPUS, window=2)
assert _cooc.shape == (39, 39), f"build_cooccurrence: 어휘 39개여야 합니다. 현재 {_cooc.shape}"
assert _cooc.sum() == 4032, f"build_cooccurrence: 창 2의 동시 출현 총합이 다릅니다. 현재 {_cooc.sum():.0f}"

_W, _C, _b, _c, _losses = glove_train(_cooc, dim=20, epochs=200, seed=0)
assert _W.shape == (39, 20) and _C.shape == (39, 20), "glove_train: W, C 의 모양은 (어휘 수, 차원) 입니다"
assert _b.shape == (39,) and _c.shape == (39,), "glove_train: 편향 b, c 의 모양은 (어휘 수,) 입니다"
assert len(_losses) == 200, "glove_train: 에포크마다 손실을 기록하세요"
assert _losses[0] > 100 and _losses[-1] < 0.01, f"glove_train: 손실이 충분히 줄지 않았습니다({_losses[0]:.2f} → {_losses[-1]:.4f}). err 와 AdaGrad 갱신을 확인하세요"
assert np.all(np.isfinite(_W)) and np.all(np.isfinite(_losses)), "glove_train: nan/inf 가 나오면 안 됩니다"

_E = _W + _C
_E /= np.clip(np.linalg.norm(_E, axis=1, keepdims=True), 1e-12, None)
_vi = {w: i for i, w in enumerate(_vocab)}
DOMAINS = {
    "배송": "택배 배송 도착 지연 조회 기사 주소 예정 변경 방문 연락".split(),
    "환불": "환불 반품 금액 계좌 요청 부족 처리 불량 상품".split(),
    "결제": "카드 결제 승인 취소 포인트 무통장 입금 중복 오류".split(),
    "감정": "친절 빠르 만족 안내 불편 실망 서비스 상담 처리".split(),
}
_probe = {"택배": "배송", "환불": "환불", "카드": "결제", "친절": "감정"}
for _w, _gold in _probe.items():
    _scores = {d: float(np.mean([_E[_vi[x]] @ _E[_vi[_w]] for x in ws if x in _vi])) for d, ws in DOMAINS.items()}
    assert max(_scores, key=_scores.get) == _gold, f"glove_train: '{_w}' 는 {_gold} 도메인과 가장 가까워야 합니다. 현재 {_scores}"

for _w in ["택배", "환불", "카드"]:
    _sims = _E @ _E[_vi[_w]]
    _near = [(w, _sims[j]) for j, w in enumerate(_vocab) if j != _vi[_w]]
    _top = [w for w, _ in sorted(_near, key=lambda x: -x[1])[:5]]
    assert sum(w in DOMAINS[_probe[_w]] for w in _top) >= 4, f"glove_train: '{_w}' 의 이웃 5개 중 4개 이상이 같은 도메인이어야 합니다. 현재 {_top}"

assert subword_ngrams("배송") == ["<배", "배송", "송>", "<배송", "배송>", "<배송>"], f"subword_ngrams: '배송'의 2~4-gram 이 다릅니다. 현재 {subword_ngrams('배송')}"
assert "<배" in subword_ngrams("배송하다") and "배송" in subword_ngrams("배송하다"), "subword_ngrams: '배송하다'는 '배송'의 조각을 공유해야 합니다"

_v1 = hash_vector("배송")
_v2 = hash_vector("배송")
assert _v1.shape == (2 ** 18,) and np.allclose(_v1, _v2), "hash_vector: 같은 단어는 항상 같은 벡터여야 합니다"
assert _v1.sum() == 6, "hash_vector: n-gram 수만큼 버킷 값이 더해져야 합니다"


def _cos(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


assert _cos(hash_vector("배송"), hash_vector("배송지")) > 0.3, "hash_vector: '배송'과 '배송지'는 조각을 공유해 가까워야 합니다"
assert _cos(hash_vector("배송"), hash_vector("환불")) == 0.0, "hash_vector: 공유하는 n-gram 이 없으면 코사인은 0 입니다"
assert _cos(hash_vector("택배가"), hash_vector("택배")) > 0.3, "hash_vector: 조사가 붙은 미등록어도 어간과 가까워야 합니다"

assert np.isclose(spearman([1, 2, 3], [10, 20, 30]), 1.0), "spearman: 같은 순서면 1.0"
assert np.isclose(spearman([1, 2, 3], [3, 2, 1]), -1.0), "spearman: 반대 순서면 -1.0"
assert np.isclose(spearman([3, 1, 2], [30, 10, 20]), 1.0), "spearman: 값의 크기가 아니라 순위를 비교합니다"
print("✅ 모든 테스트 통과!")
