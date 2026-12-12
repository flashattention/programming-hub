"""프로젝트 1단계: 한국어 BPE 토크나이저 학습.

작은 고객 상담 말뭉치로 BPE를 학습하고, 토큰화·복원·fertility를 확인합니다.
실제 프로젝트에서는 이 토크나이저를 저장해 미니 GPT 학습에 그대로 씁니다.
"""

from tokenizers import Tokenizer, models, pre_tokenizers, trainers

corpus = [
    "안녕하세요 주문한 상품이 아직 도착하지 않았습니다",
    "배송 조회를 하니 물류센터에 있다고 나옵니다",
    "환불을 요청하려면 주문번호를 알려 주세요",
    "상품이 파손되어 교환이 필요합니다",
    "결제 금액이 잘못 청구되었습니다",
    "배송지를 변경하고 싶습니다",
    "고객센터 상담원이 친절하게 안내해 주었습니다",
    "리뷰 작성 이벤트에 참여하고 싶습니다",
    "쿠폰이 적용되지 않아 다시 문의드립니다",
    "주문을 취소하고 환불받고 싶습니다",
] * 8

tokenizer = Tokenizer(models.BPE(unk_token="<unk>"))
tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
trainer = trainers.BpeTrainer(
    vocab_size=160,
    special_tokens=["<unk>", "<pad>", "<s>", "</s>"],
    min_frequency=2,
    show_progress=False,
)
tokenizer.train_from_iterator(corpus, trainer)

print("어휘 크기:", tokenizer.get_vocab_size())
vocab = tokenizer.get_vocab()
print("특수 토큰:", [t for t in ["<unk>", "<pad>", "<s>", "</s>"] if t in vocab])
print("짧은 토큰 예:", sorted(vocab, key=len)[:15])

tests = [
    "배송이 너무 늦어서 환불하고 싶어요",
    "주문번호 ORD-2026-00123을 확인해 주세요",
    "상품이 파손되어 교환을 요청합니다",
]

print()
print(f"{'문장':<32}{'토큰 수':>8}{'fertility':>10}")
for text in tests:
    enc = tokenizer.encode(text)
    words = len(text.split())
    print(f"{text:<32}{len(enc.ids):>8}{len(enc.ids) / words:>10.2f}")
    print("  토큰:", enc.tokens)
    print("  복원:", tokenizer.decode(enc.ids))

print()
print("설계 메모:")
print("- <unk>·<pad>·<s>·</s> 같은 특수 토큰을 명시합니다.")
print("- 어휘 크기는 fertility와 모델 크기의 trade-off입니다.")
print("- 도메인 용어(주문번호, 환불)가 잘게 쪼개지면 토큰을 추가하거나 정규화합니다.")
print("- 토크나이저 JSON을 저장하면 학습·추론에서 같은 어휘를 재사용할 수 있습니다.")
