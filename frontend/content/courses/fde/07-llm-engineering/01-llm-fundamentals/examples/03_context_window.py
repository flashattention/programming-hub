"""컨텍스트 예산 계산 — 창(window) 안에 무엇을 넣을 수 있을까요?

시스템 프롬프트, 대화 기록, 검색 문서, 출력 예약분이 하나의 창을 나눠 씁니다.
여기서는 tiktoken 으로 실제 토큰을 세고, 출력용 여유를 남긴 채 오래된 메시지를
잘라 봅니다. 마지막에 hublab.llm 을 Mock 으로 호출해 usage 집계를 확인합니다.
"""

from __future__ import annotations

import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")

WINDOW = 4_000   # 모델이 한 번에 볼 수 있는 토큰 (예시로 작게 잡음)
RESERVE = 500    # 출력용으로 비워 둘 토큰

SYSTEM = (
    "당신은 한빛물류 고객센터 상담원입니다. 주문·배송·반품 문의에 답합니다. "
    "확인되지 않은 내용은 추측하지 말고 담당자에게 연결한다고 안내합니다."
)

history = [
    {"role": "user", "content": "안녕하세요. 지난주에 주문한 모니터가 아직 안 왔어요."},
    {"role": "assistant", "content": "안녕하세요. 주문번호를 알려 주시면 배송 상태를 확인하겠습니다."},
    {"role": "user", "content": "주문번호는 HB-8001 입니다."},
    {"role": "assistant", "content": "HB-8001은 12월 9일에 출고되었고 현재 배송 중입니다."},
    {"role": "user", "content": "배송지 주소를 잘못 입력한 것 같아요. 바꿀 수 있나요?"},
    {"role": "assistant", "content": "배송 출발 전이면 변경할 수 있습니다. 새 주소를 알려 주세요."},
    {"role": "user", "content": "서울시 마포구 월드컵로 12, 3층으로 바꾸고 싶습니다."},
    {"role": "assistant", "content": "주소 변경 요청을 접수했습니다. 처리 결과는 문자로 안내드립니다."},
    {"role": "user", "content": "그리고 혹시 파손되면 반품은 어떻게 하나요? 보험은 되나요?"},
]


def ntok(text: str) -> int:
    return len(ENC.encode(text))


def message_cost(message: dict) -> int:
    """메시지 본문 + 역할 등 메타데이터의 대략적인 토큰 비용."""
    return ntok(message["content"]) + 4


def fit_messages(messages: list[dict], window: int, reserve: int) -> tuple[list[dict], int, int]:
    """최근 메시지부터 채워 예산에 맞추고, (남긴 메시지, 버린 수, 남은 여유)를 돌려줍니다."""
    budget = window - reserve
    kept: list[dict] = []
    used = 0
    for message in reversed(messages):
        cost = message_cost(message)
        if kept and used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()
    return kept, len(messages) - len(kept), budget - used


print(f"창 {WINDOW}토큰, 출력 예약 {RESERVE}토큰, 기록 예산 {WINDOW - RESERVE}토큰")
print(f"시스템 프롬프트: {ntok(SYSTEM)}토큰")
print()

for i, message in enumerate(history, start=1):
    print(f"{i:2d}. {message['role']:9s} {message_cost(message):4d}토큰  {message['content'][:34]}")

kept, dropped, left = fit_messages(history, WINDOW, RESERVE)
print(f"\n남긴 메시지 {len(kept)}개, 버린 메시지 {dropped}개, 남은 여유 {left}토큰")
print(f"실제 입력 추정: 시스템 {ntok(SYSTEM)} + 기록 {sum(message_cost(m) for m in kept)} 토큰")

# 잘린 대화로 호출합니다. Mock 모드에서도 usage 는 계산됩니다.
response = llm.chat(
    kept,
    system=SYSTEM,
    mock="[Mock] 주소 변경은 출고 전까지 가능합니다. 파손 시 수령 후 7일 내 반품 접수해 주세요.",
)
print("\n응답:", response.text)
print("usage:", response.usage, "| stop_reason:", response.stop_reason)

print("\n정리")
print("- 입력과 출력은 같은 창을 나눠 씁니다. 출력 예약분을 먼저 빼고 기록을 채웁니다.")
print("- 잘라야 할 때는 오래된 턴부터 버리되, 시스템 프롬프트와 최근 맥락은 남깁니다.")
print("- 정말 필요한 이전 사실은 잘라 버리지 말고 요약해 시스템 프롬프트에 붙입니다.")
