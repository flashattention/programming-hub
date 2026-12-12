"""스무딩과 퍼플렉시티: 못 본 n-gram 에 확률을 나눠 주고, 모델을 숫자로 평가합니다.

- MLE, add-k(라플라스), 선형 보간(interpolation)
- 퍼플렉시티 = 처음 보는 문장에서 '다음 토큰 후보가 평균 몇 개로 느껴지는가'
"""

import math
from collections import Counter
from pathlib import Path

from kiwipiepy import Kiwi

kiwi = Kiwi()


def tok(text: str) -> list[str]:
    return [t.form for t in kiwi.tokenize(text)]


lines = (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").split("\n")
train = [tok(line) for line in lines if line.strip()]
heldout = [tok(s) for s in [
    "배송이 아직 안 됐어요",
    "환불은 어디서 하나요",
    "상품이 너무 좋아요",
    "주문한 상품을 교환하고 싶어요",
    "결제 취소가 안 돼요",
    "포장이 생각보다 아쉬워요",
    "교환 요청을 취소하고 싶어요",
    "환불이 언제 되나요",
]]

BOS, EOS, UNK = "<s>", "</s>", "<unk>"
vocab = {w for s in train for w in s} | {EOS, UNK}
V = len(vocab)

# n-gram 개수: counts[n][(w1, ..., wn)]
counts = {n: Counter() for n in (1, 2, 3)}
for s in train:
    tokens = [BOS, BOS, *s, EOS]
    for n in (1, 2, 3):
        for i in range(2, len(tokens)):
            counts[n][tuple(tokens[i - n + 1 : i + 1])] += 1
context = {n: Counter() for n in (2, 3)}  # 문맥(앞 n-1 개)의 개수
for n in (2, 3):
    for gram, c in counts[n].items():
        context[n][gram[:-1]] += c
total_tokens = sum(counts[1].values())


def p_addk(gram: tuple[str, ...], k: float) -> float:
    """add-k: 모든 n-gram 을 k 번씩 더 본 것처럼 센다."""
    n = len(gram)
    if n == 1:
        return (counts[1][gram] + k) / (total_tokens + k * V)
    return (counts[n][gram] + k) / (context[n][gram[:-1]] + k * V)


def p_interp(gram: tuple[str, ...], lambdas=(0.1, 0.3, 0.6), k: float = 0.1) -> float:
    """선형 보간: 트라이그램·바이그램·유니그램 추정을 섞는다. 가장 낮은 차수만 add-k 로 0을 막는다."""
    l1, l2, l3 = lambdas
    parts = [(l1, p_addk(gram[-1:], k))]
    if context[2][gram[-2:-1]]:  # 본 적 있는 문맥일 때만 그 차수의 추정을 쓴다
        parts.append((l2, counts[2][gram[-2:]] / context[2][gram[-2:-1]]))
    if context[3][gram[:-1]]:
        parts.append((l3, counts[3][gram] / context[3][gram[:-1]]))
    weight = sum(w for w, _ in parts)  # 빠진 차수의 가중치는 나머지에 비례 배분 → 확률의 합이 1로 유지된다
    return sum(w * p for w, p in parts) / weight


def perplexity(sents: list[list[str]], prob) -> float:
    """PP = exp( -(1/N) Σ ln P(w_i | 문맥) ).  N 은 </s> 를 포함한 토큰 수."""
    log_sum, n_tokens = 0.0, 0
    for s in sents:
        tokens = [BOS, BOS, *[w if w in vocab else UNK for w in s], EOS]
        for i in range(2, len(tokens)):
            p = prob(tuple(tokens[i - 2 : i + 1]))
            if p == 0:
                return math.inf
            log_sum += math.log(p)
            n_tokens += 1
    return math.exp(-log_sum / n_tokens)


print(f"학습 {len(train)}문장, 평가 {len(heldout)}문장, 어휘 V={V}\n")

print("=== 1. 스무딩 전후의 확률: P(w | 안) ===")
print(f"  {'w':<6}{'개수':>4}{'MLE':>8}{'add-1':>8}{'add-0.1':>9}")
for w in ["되", "오", "늦", UNK]:
    c = counts[2][("안", w)]
    mle = c / context[2][("안",)]
    print(f"  {w:<6}{c:>4}{mle:>8.3f}{p_addk(('안', w), 1):>8.3f}{p_addk(('안', w), 0.1):>9.3f}")
print(f"  → add-1 은 본 적 없는 {V - 2}개 단어에 각각 1/{context[2][('안',)] + V} 씩 나눠 주느라, 실제로 본 '되'의 확률을 0.57 에서 크게 깎습니다.")
print("    어휘가 클수록 이 '세금'이 심해져서 실무에서는 k 를 1보다 훨씬 작게 잡거나 다른 방법을 씁니다.\n")

print("=== 2. 퍼플렉시티 비교 (낮을수록 좋음) ===")
rows = [
    ("균등 분포(아무것도 모름)", lambda g: 1 / V),
    ("유니그램  add-0.1", lambda g: p_addk(g[-1:], 0.1)),
    ("바이그램  MLE(스무딩 없음)", lambda g: counts[2][g[-2:]] / context[2][g[-2:-1]] if context[2][g[-2:-1]] else 0.0),
    ("바이그램  add-1", lambda g: p_addk(g[-2:], 1)),
    ("바이그램  add-0.1", lambda g: p_addk(g[-2:], 0.1)),
    ("트라이그램 add-0.1", lambda g: p_addk(g, 0.1)),
    ("보간(1·2·3-gram)", p_interp),
]
print(f"  {'모델':<22}{'학습 데이터':>10}{'평가 데이터':>10}")
for name, prob in rows:
    print(f"  {name:<22}{perplexity(train, prob):>12.2f}{perplexity(heldout, prob):>12.2f}")
print("  → 균등 분포의 퍼플렉시티는 정확히 어휘 크기 V 입니다. '후보가 V개'라는 뜻이기 때문입니다.")
print("  → 스무딩 없는 MLE 는 평가 데이터에서 무한대(inf): 못 본 바이그램 하나가 확률 0을 만듭니다.")
print("  → 트라이그램은 문맥이 길어 더 정확할 것 같지만 평가 데이터에서 바이그램보다 나쁩니다. 40문장으로는 3-단어 문맥 대부분이")
print("    한두 번뿐이라, add-k 가 더한 가짜 개수(k·V)가 실제 개수를 압도합니다.")
print("  → 보간은 긴 문맥을 믿을 수 있을 때만 쓰고 아니면 짧은 문맥으로 물러나므로 가장 안정적입니다.\n")

print("=== 3. k 고르기: 평가 데이터로 측정한다 ===")
for k in (1, 0.5, 0.1, 0.05, 0.01, 0.001):
    pp = perplexity(heldout, lambda g, k=k: p_addk(g[-2:], k))
    print(f"  k={k:<6} 바이그램 퍼플렉시티 {pp:7.2f}  " + "#" * int(pp))
print("  → k 가 너무 크면 본 것을 덜 믿고, 너무 작으면 못 본 것에 지나치게 큰 벌점을 줍니다. 가운데 어딘가에 최적이 있습니다.")
