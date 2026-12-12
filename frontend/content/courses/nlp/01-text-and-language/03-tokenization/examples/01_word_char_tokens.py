"""토큰 단위 비교: 어절(공백) · 문자 · 자모 · 형태소.

같은 말뭉치를 네 가지 단위로 쪼개고, 어휘 크기와 토큰 수가 어떻게 달라지는지 봅니다.
"""

import unicodedata
from collections import Counter

from kiwipiepy import Kiwi

corpus = [
    "학교가 집에서 멀어요",
    "학교를 오늘은 쉬었어요",
    "학교에서 친구를 만났어요",
    "학교는 내일도 쉬어요",
    "친구가 학교까지 걸어왔어요",
    "친구와 집에서 놀았어요",
    "집이 학교에서 가까워요",
    "친구는 집까지 걸었어요",
]

kiwi = Kiwi()


def by_space(s: str) -> list[str]:
    return s.split()


def by_char(s: str) -> list[str]:
    return [c for c in s if not c.isspace()]


def by_jamo(s: str) -> list[str]:
    # NFD 로 풀면 완성형 한글이 초성·중성·종성 자모로 나뉜다
    return [c for c in unicodedata.normalize("NFD", s) if not c.isspace()]


def by_morph(s: str) -> list[str]:
    return [t.form for t in kiwi.tokenize(s)]


tokenizers = {"어절(공백)": by_space, "문자(음절)": by_char, "자모": by_jamo, "형태소": by_morph}

sample = corpus[2]
print("문장:", sample)
for name, fn in tokenizers.items():
    toks = fn(sample)
    shown = [unicodedata.normalize("NFC", t) if name != "자모" else t for t in toks]
    print(f"  {name:<8} {len(toks):>2}개  {shown}")

print("\n말뭉치 8문장 전체 통계")
print(f"  {'단위':<8}{'토큰 수':>8}{'어휘 크기':>10}{'1번만 나온 어휘':>14}")
for name, fn in tokenizers.items():
    counts = Counter(tok for s in corpus for tok in fn(s))
    once = sum(1 for c in counts.values() if c == 1)
    print(f"  {name:<8}{sum(counts.values()):>10}{len(counts):>12}{once:>16}")

print("\n'학교'가 들어간 어절 토큰:", sorted({w for s in corpus for w in s.split() if w.startswith("학교")}))
print("→ 어절 단위에서는 '학교가', '학교를', '학교에서' …가 전부 서로 다른 단어입니다.")
print("  조사·어미가 붙을 때마다 새 단어가 생기므로 어휘는 끝없이 늘고, 대부분은 한두 번만 나옵니다.")

morph_counts = Counter(tok for s in corpus for tok in by_morph(s))
print("\n형태소 빈도 상위:", morph_counts.most_common(8))
print("→ 형태소로 나누면 '학교', '친구', '집'이 각각 하나의 토큰으로 모이고, 조사·어미도 재사용됩니다.")

# 새 문장에서 '모르는 토큰' 비율
new = "친구를 학교까지 데려다줬어요"
print(f"\n새 문장: {new}")
for name, fn in tokenizers.items():
    vocab = {tok for s in corpus for tok in fn(s)}
    toks = fn(new)
    unk = [t for t in toks if t not in vocab]
    print(f"  {name:<8} 모르는 토큰 {len(unk)}/{len(toks)}  {unk}")
print("→ 단위가 작을수록 '처음 보는 토큰'은 줄지만, 토큰 하나가 가진 뜻도 줄고 문장이 길어집니다.")
