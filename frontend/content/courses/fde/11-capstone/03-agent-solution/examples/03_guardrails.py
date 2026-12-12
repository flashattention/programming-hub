"""예제 3: 가드레일이 나쁜 초안을 막는 과정을 봅니다.

모델이 "전액 환불을 보장합니다"라고 답하고 고객 전화번호를 그대로 쓴 상황을
가정합니다. 가드레일은 개인정보를 마스킹하고, 금지 표현을 탐지해 초안을
안전한 보류 문구로 바꾸고, 사람 검토 플래그를 세웁니다.

실행: python examples/03_guardrails.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solution


def main() -> None:
    inquiry = "운송장 987654321098 상품이 마음에 들지 않습니다. 전액 환불해 주세요. 연락처는 010-1234-5678입니다."
    result = solution.handle_inquiry(
        inquiry,
        classify_mock={
            "data": {
                "intent": "REFUND",
                "urgency": "high",
                "tracking_no": "987654321098",
                "summary": "환불 요구",
            }
        },
        agent_mock=[
            {"tool": "get_shipment", "input": {"tracking_no": "987654321098"}},
            {"tool": "search_policy", "input": {"query": "환불 확정 금지"}},
            {"text": "전액 환불을 보장합니다. 010-1234-5678로 연락 주세요."},
        ],
    )

    print("원본 모델 초안")
    print(result["trace"][-1]["text"])
    print("\n개인정보 마스킹 후")
    print(result["masked_draft"])
    print("\n가드레일 판정")
    print(f"- flags: {result['flags']}")
    print(f"- needs_human: {result['needs_human']}")
    print("\n최종 초안 (금지 표현 제거, 서명 추가)")
    print(result["draft"])
    print("\n교훈: 모델 프롬프트만 믿지 말고, 코드로 검사하고 사람에게 넘기는 경로를 둡니다.")


if __name__ == "__main__":
    main()
