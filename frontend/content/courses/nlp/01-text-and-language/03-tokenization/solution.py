"""실습: 형태소 토큰화 → 어휘 사전 → 정수 인코딩

고객 리뷰를 모델에 넣을 수 있는 정수 ID 열로 바꾸는 과정을 직접 만듭니다.

1. content_tokens(text)
   - kiwi.tokenize(text) 결과에서 '내용어'만 골라 리스트로 반환합니다.
   - 명사(태그가 NNG 또는 NNP)는 형태(t.form)를 그대로 넣습니다.
   - 동사·형용사(태그가 VV 또는 VA 로 '시작')는 원형(t.lemma, 예: '춥다')을 넣습니다.
     (불규칙 활용은 태그가 'VV-I', 'VA-I' 처럼 나오므로 startswith 로 검사합니다.)
   - 그 밖의 품사(조사, 어미, 보조 용언 VX, 부사 등)는 버립니다.
2. build_vocab(token_lists, min_freq=1)
   - {"<pad>": 0, "<unk>": 1} 로 시작합니다.
   - 전체 빈도가 min_freq 이상인 토큰만, 빈도 높은 순(같으면 가나다순=문자열 오름차순)으로 2, 3, 4 … 를 매깁니다.
3. encode(vocab, tokens, max_len)
   - 토큰을 ID 로 바꿉니다. 사전에 없으면 <unk> 의 ID.
   - 길이가 max_len 보다 길면 앞에서부터 max_len 개만 남기고, 짧으면 뒤를 <pad> 의 ID 로 채웁니다.
4. oov_rate(vocab, token_lists)
   - 전체 토큰 중 사전에 없는 토큰의 비율(0.0 ~ 1.0). 토큰이 하나도 없으면 0.0.
"""

from collections import Counter

from kiwipiepy import Kiwi

kiwi = Kiwi()

PAD, UNK = "<pad>", "<unk>"


def content_tokens(text: str) -> list[str]:
    out: list[str] = []
    for t in kiwi.tokenize(text):
        if t.tag in ("NNG", "NNP"):
            out.append(t.form)
        elif t.tag.startswith(("VV", "VA")):
            out.append(t.lemma)
    return out


def build_vocab(token_lists: list[list[str]], min_freq: int = 1) -> dict[str, int]:
    vocab = {PAD: 0, UNK: 1}
    counts = Counter(tok for toks in token_lists for tok in toks)
    for tok, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if c >= min_freq:
            vocab[tok] = len(vocab)
    return vocab


def encode(vocab: dict[str, int], tokens: list[str], max_len: int) -> list[int]:
    ids = [vocab.get(t, vocab[UNK]) for t in tokens[:max_len]]
    return ids + [vocab[PAD]] * (max_len - len(ids))


def oov_rate(vocab: dict[str, int], token_lists: list[list[str]]) -> float:
    total = sum(len(toks) for toks in token_lists)
    if total == 0:
        return 0.0
    return sum(t not in vocab for toks in token_lists for t in toks) / total


if __name__ == "__main__":
    reviews = ["배송이 빨라서 좋아요", "배송은 빠른데 포장이 아쉬워요", "포장이 꼼꼼해서 좋았어요"]
    lists = [content_tokens(r) for r in reviews]
    vocab = build_vocab(lists)
    print("토큰 :", lists)
    print("사전 :", vocab)
    print("인코딩:", [encode(vocab, toks, 5) for toks in lists])

# ------------------------------------------------------------------ 자가 채점
assert content_tokens("날씨가 추워서 문을 닫았다") == ["날씨", "춥다", "문", "닫다"], "content_tokens: 명사는 형태, 용언은 원형(lemma). 'VA-I' 같은 불규칙 태그도 포함해야 합니다"
assert content_tokens("음악을 들으며 길을 걸었다") == ["음악", "듣다", "길", "걷다"], "content_tokens: '들으며'→'듣다', '걸었다'→'걷다' 처럼 원형으로 모아야 합니다"
assert content_tokens("예쁜 꽃이 피었습니다") == ["예쁘다", "꽃", "피다"], "content_tokens: 형용사(VA)도 원형으로 넣습니다"
assert content_tokens("환불해 주세요") == ["환불"], "content_tokens: 보조 용언(VX)과 접미사(XSV), 어미는 버립니다"
assert content_tokens("배송이 너무 늦어요") == ["배송", "늦다"], "content_tokens: 부사(MAG)와 조사는 버립니다"
assert content_tokens("") == [], "content_tokens: 빈 문자열은 빈 리스트"

_lists = [["배송", "빠르다", "좋다"], ["배송", "늦다"], ["포장", "좋다"], ["배송", "포장", "가격"]]
_v = build_vocab(_lists)
assert _v == {"<pad>": 0, "<unk>": 1, "배송": 2, "좋다": 3, "포장": 4, "가격": 5, "늦다": 6, "빠르다": 7}, "build_vocab: 빈도 내림차순, 같으면 문자열 오름차순으로 ID 를 매깁니다"
_v2 = build_vocab(_lists, min_freq=2)
assert _v2 == {"<pad>": 0, "<unk>": 1, "배송": 2, "좋다": 3, "포장": 4}, "build_vocab: 빈도가 min_freq 미만인 토큰은 사전에 넣지 않습니다"
assert build_vocab([]) == {"<pad>": 0, "<unk>": 1}, "build_vocab: 토큰이 없어도 특수 토큰 2개는 있어야 합니다"

assert encode(_v2, ["배송", "늦다", "포장"], 5) == [2, 1, 4, 0, 0], "encode: 모르는 토큰은 <unk>(1), 모자란 길이는 <pad>(0)로 채웁니다"
assert encode(_v2, ["배송", "좋다", "포장", "배송"], 2) == [2, 3], "encode: max_len 보다 길면 앞에서부터 잘라 냅니다"
assert encode(_v2, [], 3) == [0, 0, 0], "encode: 빈 입력은 <pad> 만으로 채웁니다"
assert len(encode(_v, ["가격"] * 7, 7)) == 7 and encode(_v, ["가격"] * 7, 7)[-1] == 5, "encode: 길이가 정확히 max_len 이면 그대로"

assert oov_rate(_v2, [["배송", "늦다"], ["가격", "포장"]]) == 0.5, "oov_rate: 사전에 없는 토큰 수 / 전체 토큰 수"
assert oov_rate(_v, _lists) == 0.0, "oov_rate: 모두 사전에 있으면 0.0"
assert oov_rate(_v, []) == 0.0 and oov_rate(_v, [[]]) == 0.0, "oov_rate: 토큰이 없으면 0.0 (0 으로 나누지 않기)"

_train = [content_tokens(s) for s in ["배송이 빨라서 좋아요", "포장이 꼼꼼해서 좋았어요", "배송은 빠른데 포장이 아쉬워요"]]
_vv = build_vocab(_train)
assert encode(_vv, content_tokens("배송도 빠르고 포장도 좋았습니다"), 4) == [_vv["배송"], _vv["빠르다"], _vv["포장"], _vv["좋다"]], "전체 흐름: 활용형이 달라도(빨라서/빠르고, 좋아요/좋았습니다) 같은 ID 가 되어야 합니다"
print("✅ 모든 테스트 통과!")
