"""실습: add-k 스무딩 바이그램 언어 모델 만들기

토큰화된 문장들(토큰 리스트)로 바이그램 모델을 학습하고, 확률·퍼플렉시티·생성을 구현합니다.
문장 앞뒤에는 "<s>", "</s>" 를 붙여서 다룹니다.

BigramLM(k) 의 메서드를 완성하세요.

1. fit(sentences)
   - 각 문장을 ["<s>", *문장, "</s>"] 로 만들어
     self.bigram[앞][다음] (Counter 의 dict) 과 self.context[앞] (앞 토큰이 문맥으로 쓰인 횟수)를 셉니다.
   - self.vocab 은 '예측 대상이 될 수 있는 토큰'의 집합: 학습 문장의 모든 토큰 + "</s>" + "<unk>".
     ("<s>" 는 예측 대상이 아니므로 넣지 않습니다.)
2. prob(word, prev)
   - P(word | prev) = (count(prev, word) + k) / (count(prev) + k × V),  V = len(self.vocab)
   - word 가 vocab 에 없으면 "<unk>" 로 바꿔서 계산합니다.
     prev 가 "<s>" 도 아니고 vocab 에도 없으면 "<unk>" 로 바꿉니다.
3. logprob(sentence)
   - ln P(w1|<s>) + ln P(w2|w1) + … + ln P(</s>|wn) (자연로그)
4. perplexity(sentences)
   - exp( -(모든 문장의 logprob 합) / (전체 토큰 수) ).  토큰 수에는 문장마다 "</s>" 1개를 포함합니다("<s>" 는 제외).
5. generate(max_len=20)
   - "<s>" 에서 시작해, 매번 P(w | 앞)이 가장 큰 w 를 고릅니다(탐욕적 생성). 동률이면 문자열이 더 작은 것.
   - "</s>" 가 뽑히면 멈추고(결과에는 넣지 않음), 길이가 max_len 이 되어도 멈춥니다. 토큰 리스트를 반환합니다.
"""

import math
from collections import Counter

BOS, EOS, UNK = "<s>", "</s>", "<unk>"

TRAIN = [s.split() for s in [
    "배송 이 너무 늦 어요",
    "배송 이 아직 안 오 았 어요",
    "배송 은 언제 되 나요",
    "환불 이 아직 안 되 었 어요",
    "환불 은 언제 되 나요",
    "환불 하 고 싶 어요",
    "교환 하 고 싶 어요",
    "상품 이 아직 안 오 았 어요",
    "상품 을 교환 하 고 싶 어요",
    "결제 가 안 되 어요",
]]


class BigramLM:
    def __init__(self, k: float = 0.1):
        self.k = k
        self.bigram: dict[str, Counter] = {}
        self.context: Counter = Counter()
        self.vocab: set[str] = set()

    def fit(self, sentences: list[list[str]]) -> "BigramLM":
        self.vocab = {EOS, UNK}
        for sent in sentences:
            tokens = [BOS, *sent, EOS]
            self.vocab.update(sent)
            for prev, word in zip(tokens, tokens[1:]):
                self.bigram.setdefault(prev, Counter())[word] += 1
                self.context[prev] += 1
        return self

    def prob(self, word: str, prev: str) -> float:
        if word not in self.vocab:
            word = UNK
        if prev != BOS and prev not in self.vocab:
            prev = UNK
        count = self.bigram.get(prev, Counter())[word]
        return (count + self.k) / (self.context[prev] + self.k * len(self.vocab))

    def logprob(self, sentence: list[str]) -> float:
        tokens = [BOS, *sentence, EOS]
        return sum(math.log(self.prob(word, prev)) for prev, word in zip(tokens, tokens[1:]))

    def perplexity(self, sentences: list[list[str]]) -> float:
        total = sum(self.logprob(s) for s in sentences)
        n_tokens = sum(len(s) + 1 for s in sentences)
        return math.exp(-total / n_tokens)

    def generate(self, max_len: int = 20) -> list[str]:
        out: list[str] = []
        prev = BOS
        while len(out) < max_len:
            word = min(self.vocab, key=lambda w: (-self.prob(w, prev), w))
            if word == EOS:
                break
            out.append(word)
            prev = word
        return out


if __name__ == "__main__":
    lm = BigramLM(k=0.1).fit(TRAIN)
    print("P(이 | 배송) =", round(lm.prob("이", "배송"), 3))
    print("탐욕적 생성:", " ".join(lm.generate()))
    for s in ["상품 이 아직 안 되 었 어요", "어요 되 안 아직 이 상품"]:
        print(f"퍼플렉시티 {lm.perplexity([s.split()]):8.2f}  {s}")

# ------------------------------------------------------------------ 자가 채점
_lm = BigramLM(k=1.0).fit([["a", "b"], ["a", "c"], ["a", "b"]])
assert _lm.vocab == {"a", "b", "c", EOS, UNK}, "fit: vocab 은 문장의 토큰 + </s> + <unk> 입니다(<s> 는 넣지 않습니다)"
assert _lm.context[BOS] == 3 and _lm.context["a"] == 3 and _lm.context["b"] == 2, "fit: context[앞] 은 그 토큰 뒤에 무언가가 온 횟수입니다"
assert _lm.bigram["a"] == Counter({"b": 2, "c": 1}) and _lm.bigram["b"][EOS] == 2, "fit: bigram[앞][다음] 을 세고, 문장 끝에는 </s> 를 붙입니다"

assert math.isclose(_lm.prob("b", "a"), (2 + 1) / (3 + 5)), "prob: (count(prev, word) + k) / (count(prev) + k·V) — (2+1)/(3+1×5)"
assert math.isclose(_lm.prob("a", "a"), 1 / 8), "prob: 못 본 바이그램도 k / (count(prev) + k·V) 만큼의 확률을 받습니다"
assert math.isclose(_lm.prob("zzz", "a"), _lm.prob(UNK, "a")), "prob: vocab 에 없는 단어는 <unk> 로 바꿔 계산합니다"
assert math.isclose(_lm.prob("b", "zzz"), 1 / 5), "prob: 처음 보는 문맥은 <unk> 로 바꿉니다. count 가 0 이므로 k/(k·V) = 1/V"
assert math.isclose(_lm.prob("a", BOS), (3 + 1) / (3 + 5)), "prob: <s> 는 vocab 에 없어도 문맥으로는 그대로 써야 합니다"
for _prev in [BOS, "a", "b", "c", "zzz"]:
    _s = sum(_lm.prob(w, _prev) for w in _lm.vocab)
    assert math.isclose(_s, 1.0), f"prob: 문맥 {_prev!r} 에서 vocab 전체의 확률 합이 1이어야 합니다(지금 {_s:.4f})"

_lm2 = BigramLM(k=0.5).fit([["a", "b"], ["a", "c"], ["a", "b"]])
assert math.isclose(_lm2.prob("b", "a"), 2.5 / 5.5), "prob: self.k 를 사용해야 합니다(k=0.5 이면 2.5/5.5)"

_expected = math.log(4 / 8) + math.log(3 / 8) + math.log(3 / 7)
assert math.isclose(_lm.logprob(["a", "b"]), _expected), "logprob: ln P(a|<s>) + ln P(b|a) + ln P(</s>|b)"
assert math.isclose(_lm.logprob([]), math.log(1 / 8)), "logprob: 빈 문장은 ln P(</s>|<s>)"

assert math.isclose(_lm.perplexity([["a", "b"]]), math.exp(-_expected / 3)), "perplexity: exp(-logprob 합 / 토큰 수), 토큰 수는 </s> 포함 3"
_pp_two = _lm.perplexity([["a", "b"], ["a", "c"]])
_lp_two = _lm.logprob(["a", "b"]) + _lm.logprob(["a", "c"])
assert math.isclose(_pp_two, math.exp(-_lp_two / 6)), "perplexity: 여러 문장은 logprob 과 토큰 수를 각각 합친 뒤 나눕니다(문장별 평균이 아님)"

_uniform = BigramLM(k=1.0).fit([])
assert math.isclose(_uniform.perplexity([["x", "y", "z"]]), 2.0), "perplexity: 아무것도 학습하지 않은 모델은 균등 분포 → 퍼플렉시티 = V (여기서는 </s>, <unk> 로 2)"

assert _lm.generate() == ["a", "b"], "generate: 매번 확률이 가장 큰 토큰을 고르고 </s> 에서 멈춥니다"
_loop = BigramLM(k=0.01).fit([["x", "y", "x", "y", "x", "y"]])
assert _loop.generate(max_len=5) == ["x", "y", "x", "y", "x"], "generate: max_len 에 도달하면 멈춰야 합니다(탐욕적 생성은 반복에 빠질 수 있습니다)"
_tie = BigramLM(k=0.1).fit([["나"], ["가"]])
assert _tie.generate() == ["가"], "generate: 확률이 같으면 문자열이 더 작은 토큰을 고릅니다"

_big = BigramLM(k=0.1).fit(TRAIN)
_good = "상품 이 아직 안 되 었 어요".split()
_bad = "어요 되 안 아직 이 상품".split()
assert _big.perplexity([_good]) < _big.perplexity([_bad]), "자연스러운 어순의 문장이 더 낮은 퍼플렉시티를 받아야 합니다"
assert _big.perplexity(TRAIN) < BigramLM(k=5.0).fit(TRAIN).perplexity(TRAIN), "k 가 클수록 학습 데이터의 퍼플렉시티는 높아집니다"
assert _big.generate() == "배송 이 아직 안 되 나요".split(), f"generate: TRAIN 으로 학습한 모델의 탐욕적 생성 결과가 다릅니다: {_big.generate()}"
print("✅ 모든 테스트 통과!")
