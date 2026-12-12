"""한국어 서브워드 토크나이저의 비효율(fertility) 측정.

작은 말뭉치로 BPE를 학습하고, 같은 문장을
어절·문자·서브워드로 나눴을 때 토큰 수가 어떻게 달라지는지 비교합니다.
"""

from tokenizers import Tokenizer, models, pre_tokenizers, trainers

corpus = [
    "배송이 너무 늦어서 환불하고 싶어요.",
    "주문번호를 확인해 주세요.",
    "고객센터에 문의하겠습니다.",
    "상품이 파손되어 교환을 요청합니다.",
    "결제 금액이 잘못 청구되었습니다.",
    "배송지를 변경하고 싶습니다.",
    "환불 처리 상태를 알려 주세요.",
    "리뷰 작성 이벤트에 참여합니다.",
] * 3

tokenizer = Tokenizer(models.BPE(unk_token="<unk>"))
tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
trainer = trainers.BpeTrainer(
    vocab_size=80,
    special_tokens=["<unk>"],
    min_frequency=1,
    show_progress=False,
)
tokenizer.train_from_iterator(corpus, trainer)
print("학습된 어휘 크기:", tokenizer.get_vocab_size())

test_sentences = [
    "배송이 너무 늦어서 환불하고 싶어요.",
    "주문번호를 확인해 주세요.",
    "상품이 파손되어 교환을 요청합니다.",
]

print()
print(f"{'문장':<28}{'어절':>6}{'문자':>6}{'서브워드':>8}{'fertility':>10}")
for sentence in test_sentences:
    words = len(sentence.split())
    chars = len(sentence.replace(" ", ""))
    pieces = tokenizer.encode(sentence).tokens
    print(f"{sentence:<28}{words:>6}{chars:>6}{len(pieces):>8}{len(pieces) / words:>10.2f}")

print()
print("토큰 예:", tokenizer.encode(test_sentences[0]).tokens)
print("복원:", tokenizer.decode(tokenizer.encode(test_sentences[0]).ids))
print()
print("관찰:")
print("- 어휘가 작으면 한 어절이 여러 서브워드로 쪼개져 시퀀스가 길어집니다.")
print("- 시퀀스가 길면 같은 문맥 창에 들어가는 내용이 줄고 추론 비용이 늘어납니다.")
print("- 한국어 LLM을 고를 때는 어휘 크기와 함께 실제 문장의 fertility를 측정합니다.")
