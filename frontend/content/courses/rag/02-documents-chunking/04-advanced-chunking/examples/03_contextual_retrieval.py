"""contextual retrieval — 청크 앞에 '이 청크가 무엇인지' 설명을 붙여 임베딩한다.

원문에 '환불', '금액' 같은 낱말이 없는 청크도, 문서에서의 역할을 설명하는
맥락을 앞에 붙이면 그 낱말을 가진 질문과 이어진다.
LLM은 Mock 으로 고정 응답을 준다. 실제 모델의 생성 품질과는 다르지만,
맥락이 검색 벡터에 들어가는 경로는 그대로 확인할 수 있다.
"""

from hublab import embed, llm

sections = [
    ("4. 환불 절차와 기간", "결제 수단별 환불",
     "신용카드는 카드사 사정에 따라 승인 취소가 명세서에 반영되기까지 3~7일이 더 걸릴 수 있습니다."),
    ("2. 반품 배송비", "반품 배송비",
     "단순 변심으로 반품하면 왕복 배송비 6,000원을 고객이 부담합니다."),
    ("5. 교환", "교환",
     "교환은 같은 상품의 다른 색상이나 다른 크기로만 할 수 있습니다."),
]

# Mock LLM 이 돌려줄 맥락. 실제로는 문서 전체와 청크를 주고 생성한다.
mock_contexts = [
    "반품 환불 금액이 결제 수단으로 돌아오는 시점과 카드 승인 취소 반영 기간을 설명합니다.",
    "반품할 때 고객이 부담하는 왕복 배송비 금액을 설명합니다.",
    "교환으로 바꿀 수 있는 상품의 범위를 설명합니다.",
]


def build_contexts() -> list[str]:
    contexts = []
    for (section, sub, chunk), mock in zip(sections, mock_contexts):
        prompt = f"""문서: 한빛마켓 교환·반품 정책
절: {section} > {sub}
청크: {chunk}

이 청크가 문서에서 어떤 역할을 하는지 1~2문장으로 쓰세요. 원문에 없는 사실은 추가하지 마세요."""
        response = llm.chat(prompt, mock=mock)
        contexts.append(response.text)
    return contexts


contexts = build_contexts()
plain = [chunk for _, _, chunk in sections]
contextual = [f"[한빛마켓 교환·반품 정책 > {sec} > {sub}] {ctx} {chunk}"
              for (sec, sub, chunk), ctx in zip(sections, contexts)]

print("[1] LLM에 보낸 프롬프트의 첫 번째 (Mock 응답도 함께 출력)")
print("    " + "-" * 70)
print("    " + f"""문서: 한빛마켓 교환·반품 정책
    절: {sections[0][0]} > {sections[0][1]}
    청크: {sections[0][2]}""".replace("\n", "\n    "))
print("    " + "-" * 70)
print("    Mock 응답:", contexts[0])

question = "환불 금액은 언제 결제 수단으로 돌아오나요?"


def top3(texts: list[str]) -> list[tuple[float, str]]:
    vecs = embed.encode(texts, backend="hash")       # 색인
    q = embed.encode(question, kind="query", backend="hash")[0]
    scores = vecs @ q
    order = scores.argsort()[::-1][:3]
    return [(float(scores[i]), texts[i]) for i in order]


print("\n[2] 맥락 없이 색인했을 때")
for score, text in top3(plain):
    print(f"    {score:.3f}  {text[:76]}")

print("\n[3] 맥락을 붙여 색인했을 때")
for score, text in top3(contextual):
    print(f"    {score:.3f}  {text[:76]}")

print("""
[4] 읽을 것
 - 맥락이 없으면 카드 청크에는 질문의 '환불', '금액', '결제 수단'이 거의 없다.
   맥락을 붙이면 같은 원문이 질문의 낱말과 이어진다.
 - 검색은 맥락이 붙은 텍스트로 하지만, 사용자에게 보여 줄 출처는 원문이다.
   맥락과 원문을 함께 저장해야 한다.
 - 실제 LLM 맥락은 더 풍부하지만, 원문에 없는 해석을 넣으면 검색이 오염된다.
   '원문에 없는 사실을 추가하지 말 것'을 프롬프트에 넣고 표본을 검수한다.
 - 청크 8만 개라면 LLM 호출도 8만 번이다. 프롬프트 캐싱·배치·증분 색인으로
   비용을 줄일 계획을 먼저 세운다.""")
