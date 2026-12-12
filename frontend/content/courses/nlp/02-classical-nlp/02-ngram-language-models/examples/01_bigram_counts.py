"""n-gram 언어 모델의 뼈대: 세고(count) 나누기(normalize).

고객 문의 40문장으로 바이그램 모델을 만들고, 연쇄 법칙으로 문장 확률을 계산합니다.
"""

from collections import Counter, defaultdict
from pathlib import Path

from kiwipiepy import Kiwi

kiwi = Kiwi()
lines = (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").split("\n")
corpus = [[t.form for t in kiwi.tokenize(line)] for line in lines if line.strip()]
print(f"말뭉치 {len(corpus)}문장, 예: {corpus[0]}\n")

BOS, EOS = "<s>", "</s>"  # 문장의 시작과 끝도 토큰으로 다룬다

unigram: Counter = Counter()
bigram: dict[str, Counter] = defaultdict(Counter)  # bigram[앞 단어][다음 단어]
for sent in corpus:
    tokens = [BOS, *sent, EOS]
    unigram.update(tokens)
    for prev, word in zip(tokens, tokens[1:]):
        bigram[prev][word] += 1

print("=== 1. 다음 단어 분포 P(w | 앞 단어) = count(앞, w) / count(앞) ===")
for prev in [BOS, "배송", "안", "싶"]:
    total = sum(bigram[prev].values())
    dist = ", ".join(f"{w} {c}/{total}={c / total:.2f}" for w, c in bigram[prev].most_common(5))
    print(f"  {prev:<4} → {dist}")
print("  → '싶' 다음은 항상 '어요', '안' 다음은 '오/되'. 단어 하나만 봐도 다음 단어가 꽤 좁혀집니다.\n")


def p_mle(word: str, prev: str) -> float:
    """최대 가능도 추정(MLE): 센 횟수를 그대로 비율로."""
    total = sum(bigram[prev].values())
    return bigram[prev][word] / total if total else 0.0


def sentence_prob(sent: list[str], verbose: bool = False) -> float:
    tokens = [BOS, *sent, EOS]
    prob = 1.0
    for prev, word in zip(tokens, tokens[1:]):
        p = p_mle(word, prev)
        if verbose:
            print(f"      P({word} | {prev}) = {p:.3f}")
        prob *= p
    return prob


print("=== 2. 연쇄 법칙 + 마르코프 가정으로 문장 확률 계산 ===")
s = [t.form for t in kiwi.tokenize("환불이 아직 안 됐어요")]
print("  문장:", s)
p = sentence_prob(s, verbose=True)
print(f"    곱 = {p:.6f}\n")

print("=== 3. 문장 비교: 모델은 '그럴듯함'에 점수를 준다 ===")
tests = [
    "배송이 아직 안 왔어요",      # 말뭉치에 있는 문장
    "환불이 아직 안 왔어요",      # 없는 문장이지만 모든 바이그램은 본 적 있음
    "왔어요 안 아직 배송이",      # 어순이 뒤섞인 문장
    "환불이 아직 안 들어왔어요",  # 처음 보는 단어 '들어오'
]
for text in tests:
    toks = [t.form for t in kiwi.tokenize(text)]
    print(f"  P = {sentence_prob(toks):.6f}   {text}")
print("  → 둘째 문장: 학습 데이터에 없는 문장인데도 0이 아닌 확률을 받습니다. 조각(바이그램)을 조합해 일반화한 것입니다.")
print("  → 넷째 문장: 뜻이 자연스러운데도 확률이 0입니다. 한 번도 못 본 바이그램이 하나라도 있으면 곱 전체가 0이 됩니다.")
print("    이것이 '희소성(sparsity)' 문제이고, 02 예제의 스무딩이 해결책입니다.\n")

print("=== 4. 가능한 바이그램 중 실제로 본 것은 얼마나 될까 ===")
V = len(unigram)
seen = sum(len(c) for c in bigram.values())
print(f"  어휘 {V}개 → 가능한 바이그램 {V * V}개, 실제로 관찰한 것 {seen}개 ({seen / (V * V):.1%})")
print("  트라이그램이면 가능한 조합은", V**3, "개. n 이 커질수록 표는 기하급수로 커지고 거의 다 비어 있습니다.")
