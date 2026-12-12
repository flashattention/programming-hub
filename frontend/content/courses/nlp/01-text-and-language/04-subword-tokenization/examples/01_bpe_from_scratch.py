"""BPE(Byte Pair Encoding)를 처음부터: 가장 자주 붙어 나오는 쌍을 하나씩 합친다.

학습: 말뭉치 → 병합 규칙 목록(merges)
적용: 새 단어 → 문자로 쪼갠 뒤, 학습된 규칙을 '배운 순서대로' 적용
"""

from collections import Counter

corpus = (
    "배송이 빨라요 배송이 늦어요 배송은 빨랐어요 배송을 기다려요 "
    "포장이 좋아요 포장은 좋았어요 포장을 뜯었어요 "
    "환불이 늦어요 환불을 원해요 환불은 빨랐어요 "
    "상품이 좋아요 상품을 받았어요 상품은 좋았어요"
)

END = "</w>"  # 단어의 끝 표시: '요' 와 '요</w>'(단어 끝의 요)를 구분한다


def to_symbols(word: str) -> tuple[str, ...]:
    return tuple(word) + (END,)


def pair_counts(words: dict[tuple[str, ...], int]) -> Counter:
    """모든 단어에서 인접한 기호 쌍의 빈도를 센다(단어 빈도만큼 가중)."""
    pairs: Counter = Counter()
    for symbols, freq in words.items():
        for a, b in zip(symbols, symbols[1:]):
            pairs[(a, b)] += freq
    return pairs


def merge(words: dict[tuple[str, ...], int], pair: tuple[str, str]) -> dict[tuple[str, ...], int]:
    """모든 단어에서 pair 를 하나의 기호로 합친다."""
    out: dict[tuple[str, ...], int] = {}
    for symbols, freq in words.items():
        new, i = [], 0
        while i < len(symbols):
            if i + 1 < len(symbols) and (symbols[i], symbols[i + 1]) == pair:
                new.append(symbols[i] + symbols[i + 1])
                i += 2
            else:
                new.append(symbols[i])
                i += 1
        out[tuple(new)] = out.get(tuple(new), 0) + freq
    return out


# ---------------------------------------------------------------- 학습
words = {to_symbols(w): c for w, c in Counter(corpus.split()).items()}
base_vocab = sorted({s for symbols in words for s in symbols})
print(f"단어 종류 {len(words)}개, 시작 어휘(문자) {len(base_vocab)}개: {' '.join(base_vocab)}\n")

merges: list[tuple[str, str]] = []
print(f"{'단계':<4}{'합친 쌍':<16}{'빈도':>4}   '배송이' 의 현재 모습")
for step in range(1, 15):
    pairs = pair_counts(words)
    best = min(pairs, key=lambda p: (-pairs[p], p))  # 빈도 최대, 동률이면 사전순으로 앞선 쌍
    words = merge(words, best)
    merges.append(best)
    view = next(" ".join(s) for s in words if "".join(s) == "배송이" + END)
    print(f"{step:<5}{best[0] + ' + ' + best[1]:<18}{pairs[best]:>4}   {view}")

print("\n최종 어휘 = 시작 문자", len(base_vocab), "개 + 병합으로 생긴 토큰", len(merges), "개")
print("병합으로 생긴 토큰:", [a + b for a, b in merges])
print("→ 사람이 알려 주지 않았는데 '배송', '포장', '환불' 같은 명사와 '이</w>', '어요</w>' 같은 조사·어미가 토큰이 됐습니다.\n")


# ---------------------------------------------------------------- 적용
def encode(word: str) -> list[str]:
    symbols = list(to_symbols(word))
    for a, b in merges:  # 학습된 순서 그대로 적용한다
        i = 0
        while i < len(symbols) - 1:
            if symbols[i] == a and symbols[i + 1] == b:
                symbols[i : i + 2] = [a + b]
            else:
                i += 1
    return symbols


print("새 단어 인코딩")
for w in ["배송이", "환불은", "상품권이", "포장지를", "빨랐어요", "교환이"]:
    print(f"  {w:<6} → {encode(w)}")
print("→ 학습 때 못 본 '상품권이', '포장지를'도 아는 조각 + 낱글자로 표현됩니다.")
print("  다만 '교', '권', '지'처럼 시작 어휘에도 없는 글자는 여전히 표현할 수 없습니다(→ 03 예제의 바이트 단위 BPE).")
