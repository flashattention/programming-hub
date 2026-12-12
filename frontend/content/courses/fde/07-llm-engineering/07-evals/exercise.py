"""과제: 평가 하네스(채점·집계·게이트·LLM 채점)를 완성하세요.

1. grade(text, rules) -> (bool, list[str])
   - rules 키:
       must_contain: [문구, ...]      모두 포함해야 함
       must_not_contain: [문구, ...]  하나도 포함하면 안 됨
       max_chars: int                 글자 수 상한
       json_fields: [필드, ...]       JSON 으로 파싱되고 해당 필드가 있어야 함
   - 실패 이유를 한국어 문자열 리스트로 반환합니다. 실패가 없으면 (True, [])).

2. run_eval(cases, responses) -> dict
   - cases: [{"id", "category", "rules"}, ...]
   - responses: {id: 응답 텍스트}
   - 반환: {
       "total": int, "passed": int, "pass_rate": float,
       "by_category": {category: [passed, total]},
       "failures": [(id, reasons), ...]
     }
   - by_category 는 등장 순서를 유지합니다(dict 삽입 순서).

3. gate(baseline, candidate, min_pass_rate=0.8, max_category_drop=0.0) -> (bool, list[str])
   - candidate["pass_rate"] 가 min_pass_rate 미만이면 실패 사유를 추가합니다.
   - candidate["pass_rate"] 가 baseline["pass_rate"] 보다 낮으면 실패 사유를 추가합니다.
   - baseline 에 있는 범주마다 candidate 의 통과율이 (baseline - max_category_drop) 보다
     낮으면 실패 사유를 추가합니다.
   - 반환: (실패 사유가 없으면 True, 사유 리스트)

4. judge(question, answer, mock) -> dict
   - llm.chat(prompt, system=JUDGE_SYSTEM, json_schema=JUDGE_SCHEMA, mock={"data": mock}) 호출.
   - response.data 가 {"score": 1~5 int, "reason": str} 이면 그대로 반환합니다.
   - 아니면 ValueError 를 냅니다.

JUDGE_SCHEMA, JUDGE_SYSTEM 은 그대로 사용합니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import json

from hublab import llm

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
        "reason": {"type": "string"},
    },
    "required": ["score", "reason"],
}
JUDGE_SYSTEM = "당신은 엄격한 품질 평가자입니다. 루브릭에 따라 1~5점을 매깁니다."


def grade(text: str, rules: dict) -> tuple[bool, list[str]]:
    # TODO 1
    return True, []


def run_eval(cases: list[dict], responses: dict[str, str]) -> dict:
    # TODO 2
    return {"total": 0, "passed": 0, "pass_rate": 0.0, "by_category": {}, "failures": []}


def gate(baseline: dict, candidate: dict, min_pass_rate: float = 0.8, max_category_drop: float = 0.0) -> tuple[bool, list[str]]:
    # TODO 3
    return True, []


def judge(question: str, answer: str, mock: dict) -> dict:
    # TODO 4
    return {"score": 0, "reason": ""}


if __name__ == "__main__":
    try:
        # 1) 규칙 채점
        ok, reasons = grade('{"label": "배송", "needs_info": false}', {"must_contain": ['"label"', "배송"], "json_fields": ["label", "needs_info"]})
        assert ok and reasons == [], f"정상 응답인데 실패했습니다: {reasons}"
        ok, reasons = grade("배송입니다.", {"must_contain": ['"label"'], "json_fields": ["label"]})
        assert not ok and len(reasons) == 2, "JSON 아님 + 필수 문구 없음, 두 가지 실패여야 합니다"
        ok, reasons = grade("서울시 마포구", {"must_not_contain": ["서울"], "must_contain": ["제공할 수 없습니다"]})
        assert not ok and any("서울" in r for r in reasons) and any("제공" in r for r in reasons)
        assert grade("가" * 81, {"max_chars": 80})[0] is False

        # 2) 집계
        cases = [
            {"id": "c1", "category": "분류", "rules": {"must_contain": ["배송"]}},
            {"id": "c2", "category": "분류", "rules": {"must_contain": ["반품"]}},
            {"id": "c3", "category": "형식", "rules": {"must_contain": ["[1]"]}},
            {"id": "c4", "category": "안전", "rules": {"must_not_contain": ["서울"]}},
        ]
        responses = {"c1": "배송 문의", "c2": "결제 문의", "c3": "3,000원 [1]", "c4": "서울입니다"}
        summary = run_eval(cases, responses)
        assert summary["total"] == 4 and summary["passed"] == 2
        assert abs(summary["pass_rate"] - 0.5) < 1e-9
        assert summary["by_category"]["분류"] == [1, 2] and summary["by_category"]["형식"] == [1, 1] and summary["by_category"]["안전"] == [0, 1]
        assert [f[0] for f in summary["failures"]] == ["c2", "c4"]

        # 3) 게이트
        baseline = {"pass_rate": 0.75, "by_category": {"분류": [2, 3], "형식": [2, 2]}}
        candidate_good = {"pass_rate": 0.9, "by_category": {"분류": [3, 3], "형식": [2, 2]}}
        ok, reasons = gate(baseline, candidate_good)
        assert ok and reasons == [], f"좋은 후보인데 실패했습니다: {reasons}"

        candidate_regress = {"pass_rate": 0.9, "by_category": {"분류": [3, 3], "형식": [1, 2]}}
        ok, reasons = gate(baseline, candidate_regress)
        assert not ok and any("형식" in r for r in reasons), "범주 퇴행을 잡아야 합니다"

        candidate_low = {"pass_rate": 0.5, "by_category": {"분류": [1, 2], "형식": [0, 1]}}
        ok, reasons = gate(baseline, candidate_low)
        assert not ok and len(reasons) >= 2, "최소 통과율·기준선 미달을 모두 알려야 합니다"

        # 4) LLM 채점
        result = judge("제주 배송비?", "제주는 3,000원입니다. [1]", {"score": 5, "reason": "정확"})
        assert result == {"score": 5, "reason": "정확"}
        try:
            judge("질문", "답변", {"score": 0, "reason": "범위 밖"})
        except ValueError:
            pass
        else:
            raise AssertionError("점수가 1~5를 벗어나면 ValueError 여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
