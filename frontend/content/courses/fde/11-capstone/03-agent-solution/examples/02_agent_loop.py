"""예제 2: 도구 호출 루프를 한 번 끝까지 실행합니다.

Mock 모드에서는 모델 응답을 스크립트로 지정합니다. 첫 호출은 get_shipment,
두 번째는 search_policy, 세 번째는 최종 답변을 돌려주도록 정해 두면
에이전트 루프가 어떤 순서로 움직이는지 정확히 볼 수 있습니다.

실행: python examples/02_agent_loop.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solution


def main() -> None:
    inquiry = "운송장 888899990000 도착 예정일이 지났는데 아직입니다. 언제쯤 받을 수 있을까요?"
    result = solution.handle_inquiry(
        inquiry,
        classify_mock={
            "data": {
                "intent": "DELAYED",
                "urgency": "normal",
                "tracking_no": "888899990000",
                "summary": "배송 지연 문의",
            }
        },
        agent_mock=[
            {"tool": "get_shipment", "input": {"tracking_no": "888899990000"}},
            {"tool": "search_policy", "input": {"query": "배송 지연 보상 기준"}},
            {
                "text": "운송장 888899990000은 5월 5일 도착 예정이며, 5월 4일 차량 고장으로 지연되었습니다. "
                "지연 보상은 담당자가 기준을 확인한 뒤 안내드리겠습니다.\n\n한빛물류 고객지원팀 드림"
            },
        ],
    )

    print(f"분류: intent={result['intent']}, urgency={result['urgency']}, tracking={result['tracking_no']}")
    print(f"도구 호출 단계: {result['steps']}회")
    for entry in result["trace"]:
        print(f"\n[{entry['step']}] text={entry['text'][:60]!r}")
        for call, output in zip(entry["tools"], entry["results"]):
            print(f"  → {call['name']}({call['input']})")
            print(f"    {str(output)[:120]}")

    print(f"\n인용: {result['citations']}")
    print(f"사람 검토 필요: {result['needs_human']} / 플래그: {result['flags']}")
    print("\n최종 초안")
    print(result["draft"])


if __name__ == "__main__":
    main()
