"""n-gram 모델로 텍스트 생성하기: 다음 토큰을 확률에 따라 뽑아 이어 붙인다.

문자(음절) 단위 n-gram 모델을 만들고 n 과 temperature 를 바꿔 가며 생성합니다.
'다음 토큰 분포에서 샘플링 → 붙이기 → 반복'은 GPT 의 생성 루프와 구조가 같습니다.
"""

import random
from collections import Counter, defaultdict
from pathlib import Path

lines = [x for x in (Path(__file__).parent.parent / "corpus.txt").read_text(encoding="utf-8").split("\n") if x.strip()]
BOS, EOS = "^", "$"  # 문장 시작·끝 표시(문자 하나)


def train(n: int) -> dict[str, Counter]:
    """model[앞의 n-1 글자] = Counter(다음 글자)"""
    model: dict[str, Counter] = defaultdict(Counter)
    for line in lines:
        text = BOS * (n - 1) + line + EOS
        for i in range(n - 1, len(text)):
            model[text[i - n + 1 : i]][text[i]] += 1
    return model


def sample_next(counter: Counter, rng: random.Random, temperature: float = 1.0) -> str:
    """개수에 비례해 뽑는다. temperature<1 이면 자주 나온 글자에 더 쏠리고, >1 이면 고르게 퍼진다."""
    chars = sorted(counter)
    weights = [counter[c] ** (1 / temperature) for c in chars]
    return rng.choices(chars, weights=weights)[0]


def generate(model: dict[str, Counter], n: int, rng: random.Random, temperature: float = 1.0, max_len: int = 40) -> str:
    out = BOS * (n - 1)
    while len(out) < max_len + n - 1:
        ctx = out[len(out) - (n - 1) :] if n > 1 else ""
        nxt = sample_next(model[ctx], rng, temperature)
        if nxt == EOS:
            break
        out += nxt
    return out[n - 1 :]


corpus_set = set(lines)

print("=== 1. n 을 키우면 ===")
for n in (1, 2, 3, 4, 6):
    model = train(n)
    rng = random.Random(42)
    samples = [generate(model, n, rng) for _ in range(200)]
    copied = sum(s in corpus_set for s in samples) / len(samples)
    print(f"  n={n}  문맥 종류 {len(model):>3}개   학습 문장을 그대로 베낀 비율 {copied:4.0%}")
    for s in samples[:3]:
        print(f"       {s}")
print("  → n=1 은 글자 빈도만 맞춘 무작위 나열, n=2~3 은 단어 모양이 생기고, n=4 부터는 문장이 자연스러워집니다.")
print("  → 동시에 '베낀 비율'이 올라갑니다. 문맥이 길어질수록 그 문맥 뒤에 올 수 있는 글자가 학습 데이터에 한 가지뿐이기 때문입니다.")
print("    n-gram 모델은 일반화와 암기 사이의 균형을 n 하나로만 조절할 수 있습니다.\n")

print("=== 2. 새로 만들어 낸 문장 (n=3, 학습 데이터에 없는 것만) ===")
model3 = train(3)
rng = random.Random(7)
novel: list[str] = []
while len(novel) < 6:
    s = generate(model3, 3, rng)
    if s not in corpus_set and s not in novel:
        novel.append(s)
for s in novel:
    print("   ", s)
print("  → 본 적 있는 조각을 이어 붙여 새 문장을 만듭니다. 그럴듯한 것도, 앞뒤가 안 맞는 것도 나옵니다(바로 앞 2글자만 보고 다음 글자를 고르므로).\n")

print("=== 3. temperature ===")
for temp in (0.3, 1.0, 2.5):
    rng = random.Random(0)
    outs = [generate(model3, 3, rng, temperature=temp) for _ in range(300)]
    print(f"  T={temp:<4} 서로 다른 문장 {len(set(outs)):>3}/300개   예: {outs[0]} / {outs[1]}")
print("  → 낮은 temperature 는 가장 흔한 경로만 반복하고, 높은 temperature 는 다양하지만 드문(이상한) 연결을 자주 고릅니다.")
print("    이 손잡이는 LLM 의 temperature 와 같은 것입니다.\n")

print("=== 4. 다음 글자 분포 들여다보기 ===")
for ctx in ["배송", "싶어", "이 "]:
    c = model3[ctx]
    total = sum(c.values())
    print(f"  '{ctx}' 다음: " + ", ".join(f"{ch!r} {v / total:.2f}" for ch, v in c.most_common(5)))
