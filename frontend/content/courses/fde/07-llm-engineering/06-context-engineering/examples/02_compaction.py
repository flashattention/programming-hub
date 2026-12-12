"""컨텍스트 압축(compaction) — 긴 대화를 구조화된 요약으로 바꿉니다.

대화가 길어지면 오래된 턴을 요약해 창을 비웁니다. 이때 주문번호·금액·고객 제약 같은
사실은 반드시 보존해야 합니다. 요약을 만들고, 최근 턴은 그대로 남기는 흐름을 봅니다.
"""

from __future__ import annotations

import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")
LIMIT = 260

SUMMARY_SYSTEM = (
    "대화를 압축합니다. 다음 항목을 반드시 포함하세요: 목표, 확정된 사실(주문번호·금액·날짜), "
    "내린 결정, 고객 제약, 미해결 질문, 다음 단계. 없는 내용은 만들지 않습니다."
)

HISTORY = [
    {"role": "user", "content": "HB-8001 모니터가 도착했는데 화면에 금이 가 있어요."},
    {"role": "assistant", "content": "불편을 드려 죄송합니다. 사진을 확인하고 반품 또는 교환을 안내하겠습니다."},
    {"role": "user", "content": "사진은 앱에 첨부했어요. 결제 금액은 89,000원입니다."},
    {"role": "assistant", "content": "확인했습니다. 수령 후 3일 경과로 반품 기간 7일 이내입니다."},
    {"role": "user", "content": "교환보다는 환불로 해 주세요. 카드로 결제했어요."},
    {"role": "assistant", "content": "환불로 진행하겠습니다. 상품 확인 후 영업일 5일 안에 카드로 환불됩니다."},
    {"role": "user", "content": "수거는 언제 오나요? 저는 오전 9시 이후에만 집에 있어요."},
    {"role": "assistant", "content": "수거 기사 방문은 오전 9시 이후로 요청하겠습니다. 택배사는 확정되면 문자로 안내합니다."},
    {"role": "user", "content": "그리고 반품 접수번호도 알려 주세요."},
    {"role": "assistant", "content": "접수번호는 RT-2001입니다. 수거 확정 문자를 함께 보내 드리겠습니다."},
]


def ntok(text: str) -> int:
    return len(ENC.encode(text))


def tokens(messages: list[dict]) -> int:
    return sum(ntok(m["content"]) + 4 for m in messages)


def compact(messages: list[dict], keep_last: int = 2) -> tuple[list[dict], str]:
    old, recent = messages[:-keep_last], messages[-keep_last:]
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in old)
    prompt = f"다음 대화를 압축하세요.\n\n{transcript}"
    response = llm.chat(
        prompt,
        system=SUMMARY_SYSTEM,
        mock=(
            "[요약] 목표: HB-8001 모니터 파손 건 환불. "
            "확정 사실: 결제 89,000원, 수령 후 3일, 접수번호 RT-2001. "
            "결정: 교환 대신 카드 환불. 고객 제약: 오전 9시 이후 수거 방문. "
            "미해결: 수거 택배사·방문일 확정. 다음 단계: 수거 확정 문자 발송."
        ),
    )
    summary_message = {"role": "user", "content": f"[이전 대화 요약]\n{response.text}"}
    return [summary_message, *recent], prompt


before = tokens(HISTORY)
print(f"압축 전: {len(HISTORY)}개 메시지, {before}토큰")
print(f"기준 {LIMIT}토큰 초과 여부: {before > LIMIT}")

compacted, summary_prompt = compact(HISTORY)
after = tokens(compacted)

print(f"\n압축 후: {len(compacted)}개 메시지, {after}토큰")
for message in compacted:
    print(f"  {message['role']:9s} {message['content'][:70]}")

assert "[이전 대화 요약]" in compacted[0]["content"]
assert "HB-8001" in compacted[0]["content"], "주문번호는 요약에 반드시 남아야 합니다"
assert "89,000" in compacted[0]["content"], "금액은 요약에 반드시 남아야 합니다"
assert "오전 9시" in compacted[0]["content"], "고객 제약은 요약에 반드시 남아야 합니다"
assert compacted[-2:] == HISTORY[-2:], "최근 턴은 원문 그대로 남겨야 합니다"
assert after < before, "압축 후 토큰이 줄어야 합니다"
assert "HB-8001" in summary_prompt and "89,000" in summary_prompt, "요약 프롬프트에 오래된 턴의 사실이 들어가야 합니다"

next_question = "수거는 내일 오전 10시로 가능할까요?"
response = llm.chat(
    compacted + [{"role": "user", "content": next_question}],
    system="한빛물류 반품 담당자입니다.",
    mock="네, 내일 오전 10시 이후로 수거를 요청하겠습니다. 확정되면 문자로 안내드립니다.",
)
print("\n다음 질문:", next_question)
print("응답:", response.text)
print("usage:", response.usage)

print("\n정리")
print("- 압축은 오래된 턴을 구조화된 요약으로 바꿔 창을 비웁니다.")
print("- 주문번호·금액·날짜·고객 제약은 요약에서 빠지면 안 됩니다. 체크리스트로 검증하세요.")
print("- 최근 턴은 원문을 유지하고, 요약본은 시스템 메시지나 별도 메모로 두는 편이 안전합니다.")
