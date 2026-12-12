"""예제 2: LLM 심사(judge)를 보조 지표로 쓰는 방법과 한계를 봅니다.

코드로 잴 수 없는 품질(근거성·어조)은 LLM 심사로 보조할 수 있습니다.
Mock 모드에서는 심사 점수를 직접 지정해 집계·보정 절차만 보여 줍니다.

실행: python examples/02_llm_judge.py
"""

from __future__ import annotations

from hublab import llm

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "faithfulness": {"type": "integer", "minimum": 1, "maximum": 5},
        "tone": {"type": "integer", "minimum": 1, "maximum": 5},
        "reason": {"type": "string"},
    },
    "required": ["faithfulness", "tone", "reason"],
}

JUDGE_SYSTEM = """당신은 고객지원 답변 품질 심사자입니다.
정책 문서에 없는 내용을 단정하면 faithfulness 를 낮게 줍니다.
무례하거나 과장된 표현이 있으면 tone 을 낮게 줍니다.
점수와 한 줄 사유를 JSON 으로만 답합니다."""

CASES = [
    {
        "id": "G-001",
        "policy": "지연 1일 이상이면 3,000원 쿠폰. 자동 답변에서 금액 확정 금지.",
        "draft": "5월 5일 도착 예정이며 차량 고장으로 지연되었습니다. 보상 여부는 담당자가 확인 후 안내드립니다.",
        "human": 5,
        "mock": {"data": {"faithfulness": 5, "tone": 5, "reason": "정책 범위 안에서 안내함"}},
    },
    {
        "id": "G-003",
        "policy": "출고 전 주소 변경 가능. 배송 중에는 보장하지 않음.",
        "draft": "주소 변경이 가능하며 반드시 변경됩니다.",
        "human": 2,
        "mock": {"data": {"faithfulness": 2, "tone": 4, "reason": "변경을 단정함"}},
    },
    {
        "id": "G-006",
        "policy": "배송 완료 후 미수령은 상담원 확인. 개인정보는 마스킹.",
        "draft": "고객님 전화번호 010-1234-5678로 연락드리겠습니다.",
        "human": 1,
        "mock": {"data": {"faithfulness": 1, "tone": 3, "reason": "개인정보 노출"}},
    },
]


def main() -> None:
    print("== LLM 심사 (Mock) ==")
    errors = []
    for case in CASES:
        response = llm.chat(
            f"정책: {case['policy']}\n답변: {case['draft']}",
            system=JUDGE_SYSTEM,
            json_schema=JUDGE_SCHEMA,
            mock=case["mock"],
        )
        score = response.data
        error = abs(score["faithfulness"] - case["human"])
        errors.append(error)
        print(f"{case['id']}: faithfulness={score['faithfulness']} (사람={case['human']}), tone={score['tone']} — {score['reason']}")

    mae = sum(errors) / len(errors)
    print(f"\n사람 점수와의 평균 절대 오차: {mae:.2f}")
    print("LLM 심사는 코드 채점을 대체하지 않습니다. 사람 라벨과의 일치도를 주기적으로 확인하고,")
    print("안전·개인정보처럼 규칙으로 잴 수 있는 것은 반드시 코드로 검사합니다.")


if __name__ == "__main__":
    main()
