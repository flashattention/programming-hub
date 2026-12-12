"""Hugging Face tokenizers 로 BPE · WordPiece · Unigram 을 학습해 비교합니다.

세 알고리즘 모두 같은 말뭉치, 같은 어휘 크기로 학습하고 같은 문장을 토큰화합니다.
(인터넷 없이 메모리 안의 작은 말뭉치로 학습합니다. 1초 안에 끝납니다.)
"""

import itertools

from tokenizers import Tokenizer, decoders, models, normalizers, pre_tokenizers, trainers

# ---- 작은 말뭉치를 조합으로 만든다 (실제로는 수 GB 의 텍스트를 쓴다)
nouns = ["배송", "포장", "상품", "환불", "교환", "결제", "가격", "품질", "주문", "상담"]
josa = ["이", "은", "을", "도", "만"]
preds = ["빨라요", "늦어요", "좋아요", "좋았어요", "아쉬워요", "필요해요", "궁금해요", "완료됐어요", "안 돼요", "마음에 들어요"]
corpus = [f"{n}{j} {p}" for n, j, p in itertools.product(nouns, josa, preds)]
corpus += ["주문번호 A-1024 배송 조회 부탁드립니다", "무선 이어폰 왼쪽이 안 들려요", "오늘 주문하면 내일 도착하나요"] * 5
print(f"말뭉치 {len(corpus)}문장, 예: {corpus[0]!r}, {corpus[137]!r}\n")

VOCAB_SIZE = 150
SPECIALS = ["[UNK]", "[PAD]", "[CLS]", "[SEP]"]


def make(kind: str) -> Tokenizer:
    if kind == "BPE":
        tok = Tokenizer(models.BPE(unk_token="[UNK]", end_of_word_suffix="</w>"))
        trainer = trainers.BpeTrainer(vocab_size=VOCAB_SIZE, special_tokens=SPECIALS, end_of_word_suffix="</w>", show_progress=False)
        tok.pre_tokenizer = pre_tokenizers.Whitespace()
        tok.decoder = decoders.BPEDecoder(suffix="</w>")
    elif kind == "WordPiece":
        tok = Tokenizer(models.WordPiece(unk_token="[UNK]"))
        trainer = trainers.WordPieceTrainer(vocab_size=VOCAB_SIZE, special_tokens=SPECIALS, show_progress=False)
        tok.pre_tokenizer = pre_tokenizers.Whitespace()
        tok.decoder = decoders.WordPiece()
    else:  # Unigram (SentencePiece 방식: 공백을 '▁' 로 바꿔 글자처럼 다룬다)
        tok = Tokenizer(models.Unigram())
        trainer = trainers.UnigramTrainer(vocab_size=VOCAB_SIZE, special_tokens=SPECIALS, unk_token="[UNK]", show_progress=False)
        tok.pre_tokenizer = pre_tokenizers.Metaspace()
        tok.decoder = decoders.Metaspace()
    tok.normalizer = normalizers.NFKC()
    tok.train_from_iterator(corpus, trainer)
    return tok


toks = {kind: make(kind) for kind in ("BPE", "WordPiece", "Unigram")}

tests = ["배송이 좋았어요", "환불도 궁금해요", "교환만 완료됐어요", "배송비가 궁금합니다", "반품은 어떻게 하나요"]
for text in tests:
    print(f"문장: {text}")
    for kind, tok in toks.items():
        enc = tok.encode(text)
        print(f"  {kind:<10}{len(enc.tokens):>2}개  {enc.tokens}")
    print()

print("표기법 읽는 법")
print("  BPE(이 설정)  : '</w>' 가 붙은 토큰이 단어의 끝")
print("  WordPiece     : '##' 가 붙은 토큰은 앞 토큰에 이어 붙는 조각 (BERT 계열)")
print("  Unigram       : '▁' 가 붙은 토큰이 단어의 시작 (SentencePiece 식 표기: T5, ALBERT, XLNet 등)")

# ---- 인코딩 결과에 담긴 것: ID, 오프셋, 복원
bpe = toks["BPE"]
enc = bpe.encode("배송비가 궁금합니다")
print("\nBPE 인코딩 상세: '배송비가 궁금합니다'")
print("  tokens :", enc.tokens)
print("  ids    :", enc.ids)
print("  offsets:", enc.offsets, " ← 각 토큰이 원문의 몇 번째 글자인지 (NER·하이라이트에 필요)")
print("  decode :", repr(bpe.decode(enc.ids)))

wp = toks["WordPiece"]
enc = wp.encode("반품은 어떻게 하나요")
print("\nWordPiece 에서 '반품은 어떻게 하나요':", enc.tokens)
print("  decode :", repr(wp.decode(enc.ids)))
print("  → 어휘에 없는 글자가 하나라도 있으면 WordPiece 는 그 단어 전체를 [UNK] 로 바꿉니다. 원문을 되살릴 수 없습니다.")
print("\n어휘 크기: " + ", ".join(f"{k} {t.get_vocab_size()}" for k, t in toks.items()))
print("  (Unigram 은 말뭉치가 작아 후보 조각이 부족하면 목표 크기보다 작은 어휘로 끝납니다.)")
