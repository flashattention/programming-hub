"""검색 도구를 가진 에이전트 루프를 실행한다.

Mock 모델이 도구를 두 번 호출하고, 관찰을 받아 최종 답을 만든다.
"""

from hublab import llm

DOCS = [
    {"id": "c1", "text": "대성물산과의 계약에는 자동 갱신 조항이 있다."},
    {"id": "s1", "text": "지난 분기 대성물산 배송이 평균 9일 지연되었다."},
    {"id": "c2", "text": "한빛전자의 계약은 자동 갱신 조항이 없다."},
    {"id": "s2", "text": "한빛전자는 지난 분기 지연이 없었다."},
]

TOOLS = [
    {
        "name": "search_docs",
        "description": "계약·배송·정책 문서에서 관련 청크를 검색한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": {"type": "integer", "default": 2},
            },
            "required": ["query"],
        },
    }
]


def search_docs(query: str, top_k: int = 2):
    terms = set(query.split())
    scored = []
    for doc in DOCS:
        score = len(terms & set(doc["text"].split()))
        if score:
            scored.append((score, doc))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return [doc for _, doc in scored[:top_k]] or [{"id": "none", "text": "검색 결과 없음"}]


MOCK = [
    {"tool": "search_docs", "input": {"query": "자동 갱신 조항", "top_k": 2}},
    {"tool": "search_docs", "input": {"query": "배송 지연 업체", "top_k": 2}},
    "자동 갱신 조항이 있고 배송 지연이 있었던 업체는 대성물산입니다. [c1][s1]",
]


def run_agent(question, max_steps=4):
    messages = [{"role": "user", "content": question}]
    trace = []
    for step in range(max_steps):
        r = llm.chat(messages, tools=TOOLS, mock=MOCK)
        if not r.tool_calls:
            return r.text, trace
        messages.append(r.to_message())
        for call in r.tool_calls:
            result = search_docs(**call.input)
            trace.append({"step": step + 1, "tool": call.name, "input": call.input, "result": result})
            messages.append(llm.tool_result(call, result))
    return "예산을 초과했습니다.", trace


answer, trace = run_agent("자동 갱신 조항이 있고 배송 지연이 있었던 업체는?")

print("[1] 궤적")
for item in trace:
    print(f"  step {item['step']}: {item['tool']}({item['input']})")
    for doc in item["result"]:
        print(f"    - {doc['id']}: {doc['text']}")

print("\n[2] 최종 답")
print(" ", answer)

print("\n[3] 읽을 것")
print("  - 모델은 관찰 결과를 보고 다음 질의를 정한다.")
print("  - 각 도구 호출과 결과를 궤적으로 남겨야 비용·품질을 분석할 수 있다.")
print("  - 실제 시스템에서는 스텝·토큰·시간 예산을 함께 검사한다.")
print("  - 도구 설명이 모호하면 모델이 엉뚱한 도구를 고른다.")
