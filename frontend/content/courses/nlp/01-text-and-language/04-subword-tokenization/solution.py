"""실습: BPE 토크나이저 직접 구현하기

말뭉치에서 병합 규칙을 학습하고, 그 규칙으로 새 단어를 토큰화합니다.
단어는 문자 튜플 + 끝 표시 "</w>" 로 나타냅니다.  예: "배송이" → ("배", "송", "이", "</w>")

1. pair_counts(words)
   - words: {기호 튜플: 단어 빈도}
   - 인접한 기호 쌍 (a, b) 의 빈도를 Counter 로 반환합니다. 단어 빈도만큼 더합니다.
2. merge_pair(words, pair)
   - 모든 단어에서 pair 가 연속으로 나오는 곳을 하나의 기호(a + b)로 합친 새 dict 를 반환합니다.
   - 왼쪽에서 오른쪽으로, 겹치지 않게 합칩니다. ("아","아","아") 에서 ("아","아") → ("아아","아")
   - 합친 결과가 같아진 단어들은 빈도를 더합니다.
3. train_bpe(text, num_merges)
   - text 를 공백으로 나눠 단어 빈도를 세고, 각 단어를 기호 튜플로 바꿉니다.
   - num_merges 번 반복: 가장 빈도 높은 쌍을 고릅니다(동률이면 튜플 비교로 더 작은 쌍). 병합하고 기록합니다.
   - 더 합칠 쌍이 없으면 일찍 멈춥니다.
   - 병합 규칙의 리스트 [(a, b), ...] 를 학습한 순서대로 반환합니다.
4. encode(word, merges)
   - word 를 기호 리스트로 바꾸고, merges 의 규칙을 '학습된 순서대로' 하나씩 전부 적용합니다.
5. decode(tokens)
   - 토큰들을 이어 붙이고 "</w>" 를 공백으로 바꿔 원래 문자열을 되살립니다(끝 공백 제거).
"""

from collections import Counter

END = "</w>"


def to_symbols(word: str) -> tuple[str, ...]:
    return tuple(word) + (END,)


def pair_counts(words: dict[tuple[str, ...], int]) -> Counter:
    pairs: Counter = Counter()
    for symbols, freq in words.items():
        for a, b in zip(symbols, symbols[1:]):
            pairs[(a, b)] += freq
    return pairs


def _merge_symbols(symbols: list[str] | tuple[str, ...], pair: tuple[str, str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(symbols):
        if i + 1 < len(symbols) and (symbols[i], symbols[i + 1]) == pair:
            out.append(symbols[i] + symbols[i + 1])
            i += 2
        else:
            out.append(symbols[i])
            i += 1
    return out


def merge_pair(words: dict[tuple[str, ...], int], pair: tuple[str, str]) -> dict[tuple[str, ...], int]:
    out: dict[tuple[str, ...], int] = {}
    for symbols, freq in words.items():
        key = tuple(_merge_symbols(symbols, pair))
        out[key] = out.get(key, 0) + freq
    return out


def train_bpe(text: str, num_merges: int) -> list[tuple[str, str]]:
    words = {to_symbols(w): c for w, c in Counter(text.split()).items()}
    merges: list[tuple[str, str]] = []
    for _ in range(num_merges):
        pairs = pair_counts(words)
        if not pairs:
            break
        best = min(pairs, key=lambda p: (-pairs[p], p))
        words = merge_pair(words, best)
        merges.append(best)
    return merges


def encode(word: str, merges: list[tuple[str, str]]) -> list[str]:
    symbols = list(to_symbols(word))
    for pair in merges:
        symbols = _merge_symbols(symbols, pair)
    return symbols


def decode(tokens: list[str]) -> str:
    return "".join(tokens).replace(END, " ").rstrip()


if __name__ == "__main__":
    text = "배송이 빨라요 배송이 늦어요 배송은 빨랐어요 포장이 좋아요 포장은 좋았어요 환불이 늦어요"
    merges = train_bpe(text, 8)
    print("병합 규칙:", merges)
    for w in ["배송이", "포장도", "환불은"]:
        print(f"  {w} → {encode(w, merges)}")

# ------------------------------------------------------------------ 자가 채점
_w = {("a", "b", "a", "b", END): 2, ("a", "b", "c", END): 3}
_pc = pair_counts(_w)
assert _pc[("a", "b")] == 7, "pair_counts: 한 단어 안에서 두 번 나온 쌍은 두 번 세고, 단어 빈도만큼 곱합니다 (2×2 + 3 = 7)"
assert _pc[("b", "a")] == 2 and _pc[("b", "c")] == 3 and _pc[("c", END)] == 3, "pair_counts: 모든 인접 쌍을 단어 빈도만큼 더합니다"
assert ("a", "c") not in _pc, "pair_counts: 인접하지 않은 쌍은 세지 않습니다"

assert merge_pair(_w, ("a", "b")) == {("ab", "ab", END): 2, ("ab", "c", END): 3}, "merge_pair: 단어 안의 모든 (a, b) 를 'ab' 하나로 합칩니다"
assert merge_pair({("아", "아", "아", END): 1}, ("아", "아")) == {("아아", "아", END): 1}, "merge_pair: 왼쪽부터 겹치지 않게 합칩니다"
assert merge_pair({("x", "y", END): 1, ("xy", END): 4}, ("x", "y")) == {("xy", END): 5}, "merge_pair: 결과가 같아진 단어는 빈도를 더합니다"
assert merge_pair(_w, ("z", "z")) == _w, "merge_pair: 해당 쌍이 없으면 그대로"
assert _w == {("a", "b", "a", "b", END): 2, ("a", "b", "c", END): 3}, "merge_pair: 입력 dict 를 직접 고치지 말고 새 dict 를 만드세요"

_text = "배송이 빨라요 배송이 늦어요 배송은 빨랐어요 포장이 좋아요 포장은 좋았어요 환불이 늦어요"
_m = train_bpe(_text, 6)
assert _m[:3] == [("요", END), ("어", "요" + END), ("이", END)], f"train_bpe: 빈도 최대(동률이면 더 작은 튜플) 쌍부터 병합합니다. 지금 앞 3개: {_m[:3]}"
assert _m[3:6] == [("배", "송"), ("늦", "어요" + END), ("배송", "이" + END)], f"train_bpe: 병합한 뒤 쌍 빈도를 '다시' 세어야 합니다. 지금 4~6번째: {_m[3:6]}"
assert len(train_bpe("가 가", 10)) == 1, "train_bpe: 더 합칠 쌍이 없으면 멈춥니다 ('가</w>' 하나로 합쳐진 뒤에는 쌍이 없음)"
assert train_bpe("", 5) == [], "train_bpe: 빈 말뭉치는 빈 리스트"

_m12 = train_bpe(_text, 12)
assert encode("배송이", _m12) == ["배송이" + END], "encode: 자주 나온 단어는 토큰 하나가 됩니다"
assert encode("포장이", _m12) == ["포장", "이" + END], "encode: '포장' + '이</w>'"
assert encode("환불은", _m12) == ["환", "불", "은" + END], "encode: 병합 규칙이 없는 글자는 낱글자로 남습니다"
assert encode("이이", _m12) == ["이", "이" + END], "encode: '이</w>' 는 단어 끝의 '이' 에만 적용됩니다"
assert encode("ab", [("a", "b"), ("ab", END)]) == ["ab" + END] and encode("ab", [("ab", END), ("a", "b")]) == ["ab", END], "encode: 규칙은 학습된 순서대로 적용합니다(순서가 바뀌면 결과가 달라집니다)"

_sent = "포장이 좋았어요 배송도 빨랐어요"
_toks = [t for w in _sent.split() for t in encode(w, _m12)]
assert decode(_toks) == _sent, "decode: 토큰을 이어 붙이고 </w> 를 공백으로 바꾸면 원문이 됩니다"
assert decode([]) == "", "decode: 빈 리스트는 빈 문자열"
print("✅ 모든 테스트 통과!")
