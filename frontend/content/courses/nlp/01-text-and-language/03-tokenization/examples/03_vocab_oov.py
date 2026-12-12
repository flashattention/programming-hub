"""어휘 사전(vocabulary)과 미등록어(OOV): 토큰을 정수 ID 로 바꾸기.

모델은 문자열이 아니라 숫자를 받습니다. 학습 데이터로 사전을 만들고,
새 문장을 ID 로 바꿀 때 어절 단위와 형태소 단위의 차이를 측정합니다.
"""

from collections import Counter

from kiwipiepy import Kiwi

kiwi = Kiwi()

TRAIN = [
    "배송이 빨라서 좋아요",
    "배송이 너무 늦어요",
    "포장이 꼼꼼해서 좋았어요",
    "상품이 파손되어 도착했어요",
    "환불을 요청했는데 답이 없어요",
    "가격이 저렴하고 품질도 좋아요",
    "배송은 빨랐지만 포장이 아쉬워요",
    "상품을 교환하고 싶어요",
    "결제가 두 번 되었어요",
    "품질이 좋아서 다시 주문했어요",
]
TEST = [
    "배송도 빠르고 포장도 좋았습니다",
    "상품은 좋은데 가격이 아쉽네요",
    "환불이 너무 늦어서 다시 요청했습니다",
    "교환을 요청했더니 결제를 다시 하래요",
]


def word_tok(s: str) -> list[str]:
    return s.split()


def morph_tok(s: str) -> list[str]:
    return [t.form for t in kiwi.tokenize(s)]


def build_vocab(token_lists: list[list[str]], min_freq: int = 1) -> dict[str, int]:
    """특수 토큰을 앞에 두고, 빈도 높은 순으로 ID 를 매긴다."""
    counts = Counter(t for toks in token_lists for t in toks)
    vocab = {"<pad>": 0, "<unk>": 1}
    for tok, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if c >= min_freq:
            vocab[tok] = len(vocab)
    return vocab


def encode(vocab: dict[str, int], tokens: list[str]) -> list[int]:
    return [vocab.get(t, vocab["<unk>"]) for t in tokens]


for name, tok in [("어절", word_tok), ("형태소", morph_tok)]:
    vocab = build_vocab([tok(s) for s in TRAIN])
    id2tok = {i: t for t, i in vocab.items()}
    print(f"===== {name} 단위 =====")
    print(f"어휘 크기 {len(vocab)} (특수 토큰 2개 포함), 앞부분: {list(vocab)[:10]}")
    total = unk = 0
    for s in TEST:
        toks = tok(s)
        ids = encode(vocab, toks)
        total += len(ids)
        unk += ids.count(1)
        print(f"  {s}")
        print(f"    ids    : {ids}")
        print(f"    복원   : {' '.join(id2tok[i] for i in ids)}")
    print(f"  → OOV 비율 {unk}/{total} = {unk / total:.0%}\n")

print("관찰")
print("- 어절 단위는 테스트 문장의 거의 모든 토큰이 <unk> 입니다. '배송도', '포장도'는 학습 때 본 적 없는 '단어'이기 때문입니다.")
print("- 형태소 단위는 '배송', '포장', '좋', '도'를 따로 알고 있어 대부분 복원됩니다.")
print("- 그래도 '습니다', '네요', '를' 같은 학습 때 못 본 형태소는 여전히 <unk> 입니다. 이 문제를 구조적으로 없애는 것이 다음 강의의 서브워드입니다.")

# min_freq 의 효과
print("\nmin_freq 에 따른 형태소 어휘 크기:")
lists = [morph_tok(s) for s in TRAIN]
for mf in (1, 2, 3):
    print(f"  min_freq={mf} → {len(build_vocab(lists, mf))}")
print("→ 드문 토큰을 버리면 사전이 작아지지만 <unk> 가 늘어납니다. 사전 크기는 직접 정해야 하는 값입니다.")
