"""서브에이전트로 조사 분리하기 — 부모 컨텍스트를 가볍게 유지합니다.

부모 에이전트는 "조사"를 서브에이전트에 맡기고, 원문 문서 대신 압축된 보고서만 받습니다.
원문을 부모 대화에 넣는 것과 비교해 토큰 사용과 집중도를 확인합니다.
"""

from __future__ import annotations

import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")

DOCS = [
    "반품 정책 전문: 고객은 상품 수령 후 7일 이내에 반품을 신청할 수 있다. 개봉한 상품은 검수 후 반품 여부가 결정되며, 검수 결과에 따라 반품이 거절될 수 있다. 단순 변심인 경우 왕복 배송비를 고객이 부담하고, 상품 불량이나 파손인 경우 판매자가 부담한다. 반품 접수는 앱 또는 고객센터를 통해 가능하다.",
    "환불 정책 전문: 환불은 반품 상품이 확인된 후 영업일 기준 5일 안에 원결제 수단으로 처리된다. 카드 결제의 경우 카드사 정책에 따라 추가로 2~3일이 걸릴 수 있다. 무통장 입금 주문은 고객이 등록한 계좌로 환불되며, 계좌 정보가 없으면 고객센터에서 확인한다. 부분 환불은 남은 상품의 금액을 기준으로 계산한다.",
    "파손 보상 정책 전문: 배송 중 파손된 상품은 수령 후 7일 이내에 사진을 첨부해 접수해야 한다. 확인 후 교환 또는 환불 중 고객이 선택할 수 있으며, 보상 처리 결과는 영업일 기준 3일 안에 안내된다. 파손 부위가 사용 중 발생한 것으로 확인되면 보상이 제한될 수 있다. 수거는 지역에 따라 1~2일이 걸릴 수 있다.",
]

QUESTION = "파손 상품 반품 시 환불 기간과 배송비 부담을 한 문단으로 정리해 줘."

SUBAGENT_SYSTEM = (
    "당신은 정책 조사 서브에이전트입니다. 주어진 문서만 근거로, 부모 에이전트가 바로 쓸 수 있는 "
    "간결한 보고서를 만듭니다. 근거 문서 번호를 붙이고, 문서에 없는 내용은 쓰지 않습니다."
)

REPORT = (
    "파손 상품은 수령 후 7일 이내 사진 접수 시 보상 대상입니다[3]. 상품 불량·파손은 판매자가 배송비를 부담하고[1], "
    "환불은 상품 확인 후 영업일 5일 안에 원결제 수단으로 처리됩니다[2]. 수거는 지역에 따라 1~2일 걸릴 수 있습니다[3]."
)


def ntok(text: str) -> int:
    return len(ENC.encode(text))


raw_tokens = sum(ntok(d) + 4 for d in DOCS)
print(f"원문 문서 {len(DOCS)}개: {raw_tokens}토큰")

# 1) 서브에이전트: 원문을 읽고 압축 보고서를 만듭니다.
sub_prompt = f"# 문서\n" + "\n\n".join(f"[{i}] {d}" for i, d in enumerate(DOCS, start=1)) + f"\n\n# 요청\n{QUESTION}"
sub_response = llm.chat(sub_prompt, system=SUBAGENT_SYSTEM, mock=REPORT)
print(f"\n서브에이전트 입력: {ntok(sub_prompt)}토큰")
print(f"서브에이전트 보고서: {sub_response.text}")

# 2) 부모: 작업 + 보고서만 받습니다. 원문은 부모 컨텍스트에 들어가지 않습니다.
parent_messages = [
    {"role": "user", "content": "고객에게 파손 반품 안내문을 작성해 주세요."},
    {"role": "user", "content": f"[조사 보고서]\n{sub_response.text}"},
]
parent_tokens = sum(ntok(m["content"]) + 4 for m in parent_messages)
print(f"\n부모 컨텍스트: {parent_tokens}토큰 (원문 대비 {parent_tokens / raw_tokens:.0%})")
print("부모가 본 내용:")
for message in parent_messages:
    print(f"  - {message['content'][:80]}")

assert sub_response.text == REPORT
assert parent_tokens < raw_tokens / 2, "부모 컨텍스트는 원문보다 충분히 작아야 합니다"
assert not any(d in m["content"] for m in parent_messages for d in DOCS), "부모에 원문을 넣지 않습니다"
assert "[3]" in parent_messages[1]["content"], "보고서의 근거 번호가 유지되어야 합니다"

final = llm.chat(
    parent_messages,
    system="한빛물류 고객 안내문 작성자입니다. 보고서에 없는 내용은 쓰지 않습니다.",
    mock=(
        "안녕하세요. 파손 상품은 수령 후 7일 이내 사진과 함께 접수해 주시면 보상 대상입니다. "
        "상품 불량·파손의 배송비는 판매자가 부담하며, 환불은 상품 확인 후 영업일 5일 안에 처리됩니다. "
        "수거는 지역에 따라 1~2일 걸릴 수 있습니다."
    ),
)
print("\n부모 최종 답변:", final.text)
print("usage:", final.usage)

print("\n정리")
print("- 조사가 무거우면 서브에이전트에 맡기고, 부모에는 압축된 결과만 넘깁니다.")
print("- 서브에이전트에는 명확한 입력·출력 계약(보고서 형식, 근거 번호)을 줍니다.")
print("- 원문이 필요하면 부모가 아니라 서브에이전트가 다시 조회하게 합니다.")
