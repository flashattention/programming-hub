"""실습: skip-gram과 네거티브 샘플링 직접 구현하기

corpus.txt 는 고객 문의 템플릿 288문장입니다(어휘 39개, 약 1,700토큰).

1. sigmoid(x)
   - 수치 안정성을 위해 x 를 [-30, 30] 으로 자른 뒤 1/(1+exp(-x)) 를 반환합니다.
2. skipgram_pairs(tokens, window)
   - tokens: 정수 번호 리스트
   - 각 중심 위치 i 마다 창 안의 j != i 에 대해 (i, j) 튜플을 순서대로 모읍니다.
     i=0..n-1, 각 i 에서 j는 max(0,i-window) 부터 min(n,i+window+1) 까지 오름차순.
3. noise_distribution(counts)
   - counts: 단어별 빈도 배열. counts ** 0.75 를 정규화해 반환합니다(합 1).
4. train_sgns(sentences, dim=32, window=2, negatives=5, epochs=25, lr=0.05, seed=0)
   - 내부에서 정렬된 어휘와 단어→번호 사전을 만듭니다.
   - Win, Wout 을 rng.normal(0, 0.1, (V, dim)) 으로 초기화합니다.
   - 문장마다 (중심, 문맥) 쌍에 대해
       진짜: p = sigmoid(v·u), g = (1-p)·lr, Win[c] += g·u, Wout[o] += g·v
       가짜: p = sigmoid(v·u), g = -p·lr,     Win[c] += g·u, Wout[n] += g·v
     를 수행합니다. v 는 한 쌍을 처리하는 동안 복사해 두어야 합니다.
   - 에포크마다 (진짜+가짜 손실 합 / 진짜 쌍 수) 를 losses 에 기록합니다.
   - 반환: (Win, vocab, losses)
5. nearest_neighbors(word, Win, vocab, k=5)
   - Win 을 L2 정규화한 뒤 코사인 내적이 큰 순서로, 자기 자신을 제외한 (단어, 점수) k개.
"""

from collections import Counter
from pathlib import Path

import numpy as np

CORPUS = [line.split() for line in (Path(__file__).parent / "corpus.txt").read_text(encoding="utf-8").strip().split("\n")]


def sigmoid(x):
    x = np.asarray(x, dtype=float)
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def skipgram_pairs(tokens, window):
    n = len(tokens)
    pairs = []
    for i in range(n):
        for j in range(max(0, i - window), min(n, i + window + 1)):
            if i != j:
                pairs.append((i, j))
    return pairs


def noise_distribution(counts):
    weights = np.asarray(counts, dtype=float) ** 0.75
    return weights / weights.sum()


def train_sgns(sentences, dim=32, window=2, negatives=5, epochs=25, lr=0.05, seed=0):
    vocab = sorted({w for s in sentences for w in s})
    w2i = {w: i for i, w in enumerate(vocab)}
    V = len(vocab)
    counts = Counter(w for s in sentences for w in s)
    rng = np.random.default_rng(seed)
    Win = rng.normal(0, 0.1, (V, dim))
    Wout = rng.normal(0, 0.1, (V, dim))
    noise = noise_distribution([counts[w] for w in vocab])
    losses = []
    for _ in range(epochs):
        total, n = 0.0, 0
        for sent in sentences:
            ids = [w2i[w] for w in sent]
            for i, c in enumerate(ids):
                for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                    if i == j:
                        continue
                    v = Win[c].copy()

                    o = ids[j]
                    u = Wout[o].copy()
                    p = sigmoid(v @ u)
                    g = (1.0 - p) * lr
                    Win[c] += g * u
                    Wout[o] += g * v
                    total += -np.log(p + 1e-12)
                    n += 1

                    for neg in rng.choice(V, size=negatives, p=noise):
                        if neg == o:
                            continue
                        u = Wout[neg].copy()
                        p = sigmoid(v @ u)
                        g = -p * lr
                        Win[c] += g * u
                        Wout[neg] += g * v
                        total += -np.log(1.0 - p + 1e-12)
        losses.append(total / max(n, 1))
    return Win, vocab, losses


def nearest_neighbors(word, Win, vocab, k=5):
    w2i = {w: i for i, w in enumerate(vocab)}
    if word not in w2i:
        return []
    E = Win / np.clip(np.linalg.norm(Win, axis=1, keepdims=True), 1e-12, None)
    E = Win / np.clip(np.linalg.norm(Win, axis=1, keepdims=True), 1e-12, None)
    sims = E @ E[w2i[word]]
    order = [j for j in np.argsort(-sims) if vocab[j] != word][:k]
    return [(vocab[j], float(sims[j])) for j in order]


if __name__ == "__main__":
    Win, vocab, losses = train_sgns(CORPUS)
    print(f"어휘 {len(vocab)}개, 손실 {losses[0]:.3f} → {losses[-1]:.3f}")
    for w in ["택배", "환불", "카드", "친절"]:
        print(w, nearest_neighbors(w, Win, vocab, 5))

# ------------------------------------------------------------------ 자가 채점
assert np.isclose(sigmoid(0.0), 0.5), "sigmoid(0) 은 0.5 입니다"
assert np.isclose(sigmoid(1000.0), 1.0) and np.isclose(sigmoid(-1000.0), 0.0), "sigmoid: 큰 입력에서도 overflow 없이 0~1 이어야 합니다"
assert np.all((sigmoid(np.array([-5.0, -1.0, 0.0, 1.0, 5.0])) > 0) & (sigmoid(np.array([-5.0, -1.0, 0.0, 1.0, 5.0])) < 1)), "sigmoid: 출력은 0 과 1 사이입니다"

_pairs = skipgram_pairs([0, 1, 2, 3], window=1)
assert _pairs == [(0, 1), (1, 0), (1, 2), (2, 1), (2, 3), (3, 2)], f"skipgram_pairs: 창 1 의 쌍이 다릅니다. 현재 {_pairs}"
assert skipgram_pairs([0, 1], window=2) == [(0, 1), (1, 0)], "skipgram_pairs: 문장 경계를 넘지 않아야 합니다"
assert skipgram_pairs([5], window=2) == [], "skipgram_pairs: 토큰이 하나면 쌍이 없습니다"

_q = noise_distribution([100, 1, 1])
assert np.isclose(_q.sum(), 1.0) and np.all(_q > 0), "noise_distribution: 확률의 합은 1, 모든 값은 양수여야 합니다"
assert np.isclose(_q[0] / _q[1], 100 ** 0.75), "noise_distribution: 빈도의 0.75 제곱에 비례해야 합니다"
assert noise_distribution([1, 1, 1, 1]).std() < 1e-12, "noise_distribution: 빈도가 같으면 균등분포입니다"

Win, vocab, losses = train_sgns(CORPUS, dim=32, window=2, negatives=5, epochs=25, lr=0.05, seed=0)
assert Win.shape == (39, 32), f"train_sgns: Win 모양은 (어휘 수, 차원) 입니다. 현재 {Win.shape}"
assert len(losses) == 25, "train_sgns: 에포크마다 손실을 기록하세요"
assert losses[0] > losses[-1] * 1.5, f"train_sgns: 손실이 충분히 줄지 않았습니다({losses[0]:.3f} → {losses[-1]:.3f}). 경사의 부호와 학습률을 확인하세요"
assert losses[-1] < 1.8, "train_sgns: 최종 손실이 너무 큽니다. 네거티브 갱신과 v 복사를 확인하세요"

DOMAINS = {
    "배송": "택배 배송 도착 지연 조회 기사 주소 예정 변경".split(),
    "환불": "환불 반품 금액 계좌 요청 부족 처리 불량 상품".split(),
    "결제": "카드 결제 승인 취소 포인트 무통장 입금 중복 오류".split(),
    "감정": "친절 빠르 만족 안내 불편 실망 서비스 상담 처리".split(),
}
_probe = {"택배": "배송", "환불": "환불", "카드": "결제", "친절": "감정"}
E = Win / np.clip(np.linalg.norm(Win, axis=1, keepdims=True), 1e-12, None)
for _w, _gold in _probe.items():
    _scores = {d: float(np.mean([E[vocab.index(x)] @ E[vocab.index(_w)] for x in ws if x in vocab])) for d, ws in DOMAINS.items()}
    assert max(_scores, key=_scores.get) == _gold, f"train_sgns: '{_w}' 는 {_gold} 도메인과 가장 가까워야 합니다. 현재 {_scores}"

for _w in ["택배", "환불", "카드"]:
    _near = nearest_neighbors(_w, Win, vocab, 5)
    assert len(_near) == 5 and _w not in [x for x, _ in _near], f"nearest_neighbors: '{_w}' 자신을 제외한 5개를 반환하세요"
    _expected = set(DOMAINS[_probe[_w]])
    _hit = sum(x in _expected for x, _ in _near)
    assert _hit >= 3, f"nearest_neighbors: '{_w}' 의 이웃 5개 중 3개 이상이 같은 도메인 단어여야 합니다. 현재 {_near}"

_W1, _v1, _l1 = train_sgns(CORPUS, epochs=2, seed=3)
_W2, _v2, _l2 = train_sgns(CORPUS, epochs=2, seed=3)
assert np.allclose(_W1, _W2) and _v1 == _v2 and np.allclose(_l1, _l2), "train_sgns: 같은 seed 면 같은 결과가 나와야 합니다"
print("✅ 모든 테스트 통과!")
