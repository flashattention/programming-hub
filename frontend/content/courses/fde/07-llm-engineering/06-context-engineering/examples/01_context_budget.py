"""컨텍스트 예산을 나눠 봅니다 — 무엇이 창을 차지하는가.

시스템 프롬프트, 도구 스키마, 작업 상태, 대화 기록, 검색 문서, 출력 예약분이
하나의 창을 나눠 씁니다. tiktoken 으로 실제 토큰을 세고, 예산을 넘을 때
무엇을 줄일지 결정하는 과정을 확인합니다.
"""

from __future__ import annotations

import json

import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")
WINDOW = 1_600
OUTPUT_RESERVE = 300

SYSTEM = (
    "당신은 한빛물류 반품 담당 에이전트입니다. "
    "주문 상태와 정책을 확인한 뒤 가능한 해결책을 제안합니다. "
    "확인되지 않은 내용은 추측하지 않습니다."
)

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태와 수령 후 경과일을 조회한다.",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "get_policy",
        "description": "반품·환불 정책을 조회한다.",
        "input_schema": {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]},
    },
]

TASK_STATE = json.dumps(
    {
        "goal": "HB-8001 반품 가능 여부 확인 및 접수",
        "done": ["주문 조회", "정책 조회"],
        "todo": ["고객 확인", "반품 접수"],
        "constraints": ["고객은 오전 연락을 요청함", "환불은 원결제 수단으로"],
    },
    ensure_ascii=False,
)

HISTORY = [
    {"role": "user", "content": "HB-8001 모니터가 깨져서 왔어요. 반품하고 싶습니다."},
    {"role": "assistant", "content": "불편을 드려 죄송합니다. 주문 상태와 반품 정책을 확인하겠습니다."},
    {"role": "user", "content": "지난주에 받았고, 박스는 뜯었지만 화면이 깨져 있었어요."},
    {"role": "assistant", "content": "수령 후 3일 경과, 반품 기간 7일 이내입니다. 개봉 상품은 검수 후 결정됩니다."},
    {"role": "user", "content": "환불은 언제 되나요? 카드로 결제했어요."},
    {"role": "assistant", "content": "상품 확인 후 영업일 기준 5일 안에 카드로 환불됩니다."},
]

DOCS = [
    "반품 정책: 반품은 상품 수령 후 7일 이내에 신청할 수 있습니다. 개봉한 상품은 검수 후 반품 여부가 결정되며, 검수 결과에 따라 반품이 거절될 수 있습니다.",
    "환불 정책: 환불은 반품 상품 확인 후 영업일 기준 5일 안에 원결제 수단으로 처리됩니다. 카드 결제는 카드사 정책에 따라 추가로 2~3일이 걸릴 수 있습니다.",
    "배송 정책: 일반 배송은 출고 후 평균 2~3일이 걸립니다. 도서산간 지역은 1~2일이 더 걸릴 수 있고, 제주 지역은 추가 배송비 3,000원이 붙습니다.",
    "교환 정책: 단순 변심 교환은 왕복 배송비를 고객이 부담합니다. 상품 불량이나 파손은 판매자가 배송비를 부담하며, 수령 후 7일 이내에 신청해야 합니다.",
    "파손 보상: 배송 중 파손된 상품은 사진을 첨부해 접수해 주세요. 확인 후 교환 또는 환불 중 고객이 선택할 수 있으며, 보상 처리는 영업일 기준 3일 안에 안내됩니다.",
    "제주·도서산간: 제주와 도서산간은 추가 배송비가 발생하며, 배송 기간이 1~2일 더 걸립니다. 반품 시에도 왕복 추가 배송비가 발생할 수 있습니다.",
]


def ntok(text: str) -> int:
    return len(ENC.encode(text))


def ntok_messages(messages: list[dict]) -> int:
    return sum(ntok(m["content"]) + 4 for m in messages)


parts = {
    "시스템": ntok(SYSTEM),
    "도구 정의": ntok(json.dumps(TOOLS, ensure_ascii=False)),
    "작업 상태": ntok(TASK_STATE),
    "대화 기록": ntok_messages(HISTORY),
    "검색 문서": sum(ntok(d) + 4 for d in DOCS),
    "출력 예약": OUTPUT_RESERVE,
}

print(f"창 {WINDOW}토큰")
used = 0
for name, tokens in parts.items():
    used += tokens
    print(f"  {name:8s} {tokens:5d}토큰  ({tokens / WINDOW:5.1%})")
print(f"  {'합계':8s} {used:5d}토큰  ({used / WINDOW:5.1%})")
print(f"  남은 여유 {WINDOW - used}토큰")

budget = WINDOW - OUTPUT_RESERVE
remaining = budget - (parts["시스템"] + parts["도구 정의"] + parts["작업 상태"] + parts["대화 기록"])
# 검색 문서는 창의 20% 까지만 쓰는 정책을 둡니다. 남는 예산이 있어도 무한정 넣지 않습니다.
DOC_SHARE = 0.2
available = min(remaining, int(WINDOW * DOC_SHARE))
print(f"\n출력 예약을 뺀 입력 예산 {budget}토큰, 남는 예산 {remaining}토큰")
print(f"검색 문서 상한(창의 {DOC_SHARE:.0%}) {int(WINDOW * DOC_SHARE)}토큰 -> 이번 요청 허용 {available}토큰")

kept_docs = DOCS[:]
while sum(ntok(d) + 4 for d in kept_docs) > available and kept_docs:
    removed = kept_docs.pop()
    print(f"  예산 초과: 문서 제거 -> {removed[:20]}...")

print(f"남긴 문서 {len(kept_docs)}개, 사용 토큰 {sum(ntok(d) + 4 for d in kept_docs)}")

prompt = (
    f"# 작업 상태\n{TASK_STATE}\n\n"
    f"# 참고 문서\n" + "\n".join(f"- {d}" for d in kept_docs) + "\n\n"
    "# 최근 대화\n" + "\n".join(f"{m['role']}: {m['content']}" for m in HISTORY[-2:]) + "\n\n"
    "고객에게 다음 행동을 한 문장으로 안내하세요."
)

response = llm.chat(prompt, system=SYSTEM, mock="반품 접수를 진행하겠습니다. 오전에 연락드리겠습니다.")
print("\n응답:", response.text)
print("usage:", response.usage)

assert used <= WINDOW, "구성 요소 합이 창을 넘으면 안 됩니다"
assert sum(ntok(d) + 4 for d in kept_docs) <= available
assert len(kept_docs) < len(DOCS), "예산이 부족하면 우선순위가 낮은 문서부터 줄입니다"

print("\n정리")
print("- 컨텍스트는 고정된 창이 아니라 여러 구성 요소가 나눠 쓰는 예산입니다.")
print("- 출력 예약분을 먼저 빼고, 남은 양에 맞춰 기록·문서를 고릅니다.")
print("- 무엇을 버릴지 결정하는 기준(관련성·최신성·권위)을 코드와 로그로 남깁니다.")
