"""LLM 토크나이저 읽는 법: 바이트 단위 BPE, 토큰 수, 특수 토큰.

GPT 계열 토크나이저는 '문자'가 아니라 'UTF-8 바이트'에서 BPE 를 시작합니다.
시작 어휘가 256개 바이트 전부이므로 어떤 글자·이모지가 와도 [UNK] 가 생기지 않습니다.
여기서는 작은 말뭉치로 같은 구조의 토크나이저를 직접 학습해 그 성질을 확인합니다.
"""

import itertools

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

# 1) 한글 한 글자 = UTF-8 3바이트
print("=== 1. 바이트로 본 텍스트 ===")
for s in ["hello", "배송", "😀"]:
    b = s.encode("utf-8")
    print(f"  {s!r:<8} 글자 {len(s)}개 → 바이트 {len(b)}개  {list(b)}")
print("  → 병합을 하나도 배우지 않은 바이트 BPE 에게 '배송'은 토큰 6개입니다.\n")

# 2) 바이트 단위 BPE 학습
nouns = ["배송", "포장", "상품", "환불", "교환", "결제", "가격", "품질", "주문", "상담"]
josa = ["이", "은", "을", "도", "만"]
preds = ["빨라요", "늦어요", "좋아요", "좋았어요", "아쉬워요", "필요해요", "궁금해요", "완료됐어요"]
korean = [f"{n}{j} {p}" for n, j, p in itertools.product(nouns, josa, preds)]
english = [f"the {a} is {b}" for a, b in itertools.product(["order", "delivery", "refund", "price", "payment"], ["late", "fast", "done", "good", "pending"])] * 4

SPECIALS = ["<|endoftext|>", "<|user|>", "<|assistant|>"]


def train(texts: list[str], vocab_size: int) -> Tokenizer:
    tok = Tokenizer(models.BPE())
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        special_tokens=SPECIALS,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),  # 256개 바이트를 전부 시작 어휘에 넣는다
        show_progress=False,
    )
    tok.train_from_iterator(texts, trainer)
    return tok


tok = train(korean + english, vocab_size=420)
print("=== 2. 바이트 BPE (어휘 420 = 특수 3 + 바이트 256 + 병합 161) ===")
print("  어휘 크기:", tok.get_vocab_size())
for text in ["배송이 좋았어요", "the refund is late", "배송 기사님이 친절하셨어요", "🚚 delivery 완료!"]:
    enc = tok.encode(text)
    pieces = [tok.decode([i]) for i in enc.ids]  # 토큰 하나씩 복원. 글자 중간에서 잘린 토큰은 '�' 로 보인다
    print(f"  {text!r}")
    print(f"     글자 {len(text)} / 바이트 {len(text.encode())} / 토큰 {len(enc.ids)}   {pieces}")
    assert tok.decode(enc.ids) == text  # 어떤 입력이든 손실 없이 복원된다
print("  → 학습 때 본 표현은 토큰 몇 개로 줄고, 못 본 글자(기사님, 🚚)는 바이트 조각으로 풀립니다. [UNK] 는 없습니다.")
print("  → 공백이 다음 단어 토큰의 앞에 붙습니다(' 좋았어요'). 어휘 파일에서는 이 공백이 'Ġ' 로 표기됩니다:",
      [t for t in tok.encode("배송이 좋았어요").tokens][-1][:1] == "Ġ", "\n")

# 3) 학습 데이터의 언어 비중이 토큰 효율을 정한다
print("=== 3. 같은 뜻, 다른 토큰 수 ===")
en_only = train(english, vocab_size=420)  # 한국어를 한 번도 못 본 토크나이저
ko, en = "환불이 늦어요", "the refund is late"
print(f"  {'토크나이저':<18}{ko!r:>12}{en!r:>24}")
for name, t in [("영어로만 학습", en_only), ("한국어 포함 학습", tok)]:
    print(f"  {name:<18}{len(t.encode(ko).ids):>10}개{len(t.encode(en).ids):>22}개")
print("  → 토크나이저의 병합 규칙은 학습 말뭉치에서 자주 나온 바이트 열에 쓰입니다.")
print("    한국어를 적게 본 토크나이저일수록 한국어 문장이 많은 토큰으로 쪼개지고, 그만큼 비용과 컨텍스트를 더 씁니다.\n")

# 4) 특수 토큰: 텍스트가 아니라 '제어 신호'
print("=== 4. 특수 토큰 ===")
chat = "<|user|>환불이 늦어요<|assistant|>교환이 완료됐어요<|endoftext|>"
enc = tok.encode(chat)
print("  입력  :", chat)
print("  토큰  :", [tok.decode([i], skip_special_tokens=False) for i in enc.ids])
print("  ID    :", enc.ids)
print("  → 특수 토큰은 쪼개지지 않고 ID 하나가 됩니다. 채팅 모델은 이런 토큰으로 '누가 말하는지', '어디서 끝나는지'를 구분합니다.")
print("  → 사용자 입력에 특수 토큰 문자열이 그대로 들어오면 역할 경계를 위조할 수 있습니다. 서빙 코드는 사용자 텍스트의 특수 토큰을 해석하지 않게 인코딩해야 합니다.\n")

# 5) 토큰 경계는 글자 경계와 다르다
print("=== 5. 토큰 단위로 자르면 글자가 깨질 수 있다 ===")
ids = tok.encode("기사님").ids
print("  '기사님' 토큰 ID:", ids)
print("  앞 2개만 복원:", repr(tok.decode(ids[:2])), " ← 3바이트 글자의 중간에서 잘려 깨진 문자(�)가 나옵니다")
print("  → 스트리밍 출력이나 '토큰 N개로 자르기'를 구현할 때는 완성된 글자 단위로 내보내야 합니다.")
