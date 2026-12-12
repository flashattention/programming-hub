"""실습: 에이전트 검색 루프·근거 중복 제거·문서 등급 판정

1. dedupe_evidence(docs) -> list[dict]
   docs 는 {"id": ..., ...} 리스트다. id 기준으로 처음 등장한 항목만 남기고
   원래 순서를 유지한다. id 가 없는 항목은 그대로 둔다.

2. grade_docs(question, docs) -> list[dict]
   질문과 문서 텍스트의 토큰 겹침 수를 점수로 계산한다.
   점수가 0보다 큰 문서만 {"doc": doc, "score": score} 형태로 남기고,
   점수 내림차순, 동점이면 id 오름차순으로 정렬한다.

3. run_agent(question, tools, tool_impl, mock, max_steps=4) -> dict
   hublab.llm 으로 도구 호출 루프를 실행한다.
   - r.tool_calls 가 없으면 {"answer": r.text, "observations": [...], "steps": step+1}
   - 도구가 있으면 실행하고 결과를 observations 에 쌓고 llm.tool_result 로 대화에 추가한다.
   - tool_impl 에 없는 도구는 {"error": "unknown tool: 이름"} 을 관찰로 남긴다.
   - max_steps 를 넘으면 {"answer": "예산을 초과했습니다.", "observations": [...], "steps": max_steps}

힌트: re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) 로 토큰을 나누고,
      llm.chat(messages, tools=tools, mock=mock) 과 r.to_message() 를 사용합니다.
"""

import re

from hublab import llm


def _tokens(text: str) -> set[str]:
    return {w for w in re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) if len(w) >= 2}


def dedupe_evidence(docs: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for doc in docs:
        doc_id = doc.get("id")
        if doc_id is None:
            out.append(doc)
        elif doc_id not in seen:
            seen.add(doc_id)
            out.append(doc)
    return out


def grade_docs(question: str, docs: list[dict]) -> list[dict]:
    q = _tokens(question)
    graded = []
    for doc in docs:
        score = len(q & _tokens(doc.get("text", "")))
        if score > 0:
            graded.append({"doc": doc, "score": score})
    graded.sort(key=lambda item: (-item["score"], item["doc"].get("id", "")))
    return graded


def run_agent(question: str, tools: list[dict], tool_impl: dict, mock, max_steps: int = 4) -> dict:
    messages = [{"role": "user", "content": question}]
    observations = []
    for step in range(max_steps):
        r = llm.chat(messages, tools=tools, mock=mock)
        if not r.tool_calls:
            return {"answer": r.text, "observations": observations, "steps": step + 1}
        messages.append(r.to_message())
        for call in r.tool_calls:
            fn = tool_impl.get(call.name)
            if fn is None:
                result = {"error": f"unknown tool: {call.name}"}
            else:
                try:
                    result = fn(**call.input)
                except Exception as exc:  # 도구 실패도 관찰로 전달한다.
                    result = {"error": str(exc)}
            observations.append(result)
            messages.append(llm.tool_result(call, result))
    return {"answer": "예산을 초과했습니다.", "observations": observations, "steps": max_steps}


if __name__ == "__main__":
    docs = [{"id": "a", "text": "자동 갱신 조항"}, {"id": "b", "text": "배송 지연"}, {"id": "a", "text": "중복"}]
    print([d["id"] for d in dedupe_evidence(docs)])
    print(grade_docs("자동 갱신", docs))

    tools = [{"name": "search_docs", "description": "검색", "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}}}]
    impl = {"search_docs": lambda query: [{"id": "d1", "text": query}]}
    print(run_agent("반품?", tools, impl, mock=[{"tool": "search_docs", "input": {"query": "반품"}}, "반품은 7일입니다."]))

    # ------------------------------------------------------------------ 자가 채점
    docs = [
        {"id": "a", "text": "자동 갱신 조항"},
        {"id": "b", "text": "배송 지연 기록"},
        {"id": "a", "text": "중복 문서"},
        {"id": "c", "text": "자동 갱신 없음"},
        {"text": "id 없는 문서"},
    ]
    deduped = dedupe_evidence(docs)
    assert [d.get("id") for d in deduped] == ["a", "b", "c", None], f"id 기준 첫 항목만 유지: {deduped}"
    assert deduped[0]["text"] == "자동 갱신 조항", "처음 등장한 항목을 유지한다"

    graded = grade_docs("자동 갱신 조항", docs)
    assert [item["doc"]["id"] for item in graded] == ["a", "c"], f"겹침이 있는 문서만: {graded}"
    assert graded[0]["score"] == 3 and graded[1]["score"] == 2, f"점수: {graded}"
    assert grade_docs("없는단어", docs) == [], "겹침이 없으면 빈 리스트"

    tools = [
        {
            "name": "search_docs",
            "description": "문서 검색",
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        }
    ]
    impl = {"search_docs": lambda query: [{"id": "d1", "text": query}]}

    result = run_agent(
        "반품 기간은?",
        tools,
        impl,
        mock=[{"tool": "search_docs", "input": {"query": "반품 기간"}}, "반품은 7일입니다."],
    )
    assert result["answer"] == "반품은 7일입니다.", f"최종 답: {result}"
    assert result["steps"] == 2, f"도구 호출 1회 + 답변 1회: {result}"
    assert result["observations"] == [[{"id": "d1", "text": "반품 기간"}]], "도구 결과를 관찰로 남긴다"

    limited = run_agent(
        "질문",
        tools,
        impl,
        mock={"tool": "search_docs", "input": {"query": "반복"}},
        max_steps=2,
    )
    assert limited["answer"] == "예산을 초과했습니다.", f"예산 초과: {limited}"
    assert limited["steps"] == 2 and len(limited["observations"]) == 2, "스텝마다 관찰"

    unknown = run_agent(
        "질문",
        tools,
        impl,
        mock=[{"tool": "missing_tool", "input": {}}, "도구 오류를 확인했습니다."],
    )
    assert unknown["observations"][0]["error"] == "unknown tool: missing_tool", f"모르는 도구: {unknown}"
    assert unknown["answer"] == "도구 오류를 확인했습니다.", "오류를 관찰로 받고 계속 진행"

    def boom(query):
        raise RuntimeError("검색 실패")

    failed = run_agent(
        "질문",
        tools,
        {"search_docs": boom},
        mock=[{"tool": "search_docs", "input": {"query": "x"}}, "검색 실패를 보고합니다."],
    )
    assert "검색 실패" in failed["observations"][0]["error"], f"도구 예외도 관찰: {failed}"

    print("✅ 모든 테스트 통과!")
