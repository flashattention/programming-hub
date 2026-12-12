"""정답: 평가 하네스(채점·집계·게이트·LLM 채점)"""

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
    reasons: list[str] = []
    for phrase in rules.get("must_contain", []):
        if phrase not in text:
            reasons.append(f"필수 문구 없음: {phrase!r}")
    for phrase in rules.get("must_not_contain", []):
        if phrase in text:
            reasons.append(f"금지 문구 포함: {phrase!r}")
    if "max_chars" in rules and len(text) > rules["max_chars"]:
        reasons.append(f"길이 초과: {len(text)} > {rules['max_chars']}")
    if "json_fields" in rules:
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            reasons.append("JSON 파싱 실패")
        else:
            for field in rules["json_fields"]:
                if field not in payload:
                    reasons.append(f"필드 누락: {field}")
    return (not reasons, reasons)


def run_eval(cases: list[dict], responses: dict[str, str]) -> dict:
    total = 0
    passed = 0
    by_category: dict[str, list[int]] = {}
    failures: list[tuple[str, list[str]]] = []

    for case in cases:
        ok, reasons = grade(responses.get(case["id"], ""), case["rules"])
        total += 1
        passed += ok
        bucket = by_category.setdefault(case["category"], [0, 0])
        bucket[0] += ok
        bucket[1] += 1
        if not ok:
            failures.append((case["id"], reasons))

    return {
        "total": total,
        "passed": passed,
        "pass_rate": passed / total if total else 0.0,
        "by_category": by_category,
        "failures": failures,
    }


def gate(baseline: dict, candidate: dict, min_pass_rate: float = 0.8, max_category_drop: float = 0.0) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if candidate["pass_rate"] < min_pass_rate:
        reasons.append(f"전체 통과율 {candidate['pass_rate']:.0%} 이 최소 기준 {min_pass_rate:.0%} 미만입니다")
    if candidate["pass_rate"] < baseline["pass_rate"]:
        reasons.append(f"전체 통과율이 기준선보다 낮습니다 ({baseline['pass_rate']:.0%} -> {candidate['pass_rate']:.0%})")

    for category, (base_ok, base_total) in baseline["by_category"].items():
        if category not in candidate["by_category"]:
            reasons.append(f"범주 '{category}' 결과가 없습니다")
            continue
        cand_ok, cand_total = candidate["by_category"][category]
        before = base_ok / base_total if base_total else 0.0
        after = cand_ok / cand_total if cand_total else 0.0
        if after < before - max_category_drop:
            reasons.append(f"범주 '{category}' 통과율이 퇴행했습니다 ({before:.0%} -> {after:.0%})")

    return (not reasons, reasons)


def judge(question: str, answer: str, mock: dict) -> dict:
    prompt = f"# 질문\n{question}\n\n# 답변\n{answer}\n\n1점(틀림)부터 5점(정확·근거·행동 가능)까지 평가하세요."
    response = llm.chat(prompt, system=JUDGE_SYSTEM, json_schema=JUDGE_SCHEMA, mock={"data": mock})
    data = response.data
    if not isinstance(data, dict):
        raise ValueError(f"채점 결과가 객체가 아닙니다: {data!r}")
    score = data.get("score")
    if not isinstance(score, int) or not 1 <= score <= 5:
        raise ValueError(f"점수가 1~5 범위가 아닙니다: {score!r}")
    if not isinstance(data.get("reason"), str) or not data["reason"]:
        raise ValueError("채점 이유(reason)가 없습니다")
    return {"score": score, "reason": data["reason"]}


if __name__ == "__main__":
    # 1) 규칙 채점
    ok, reasons = grade('{"label": "배송", "needs_info": false}', {"must_contain": ['"label"', "배송"], "json_fields": ["label", "needs_info"]})
    assert ok and reasons == []
    ok, reasons = grade("배송입니다.", {"must_contain": ['"label"'], "json_fields": ["label"]})
    assert not ok and len(reasons) == 2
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
    assert ok and reasons == []

    candidate_regress = {"pass_rate": 0.9, "by_category": {"분류": [3, 3], "형식": [1, 2]}}
    ok, reasons = gate(baseline, candidate_regress)
    assert not ok and any("형식" in r for r in reasons)

    candidate_low = {"pass_rate": 0.5, "by_category": {"분류": [1, 2], "형식": [0, 1]}}
    ok, reasons = gate(baseline, candidate_low)
    assert not ok and len(reasons) >= 2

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
