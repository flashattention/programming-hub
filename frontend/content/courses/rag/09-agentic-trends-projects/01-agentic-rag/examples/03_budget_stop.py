"""스텝·토큰 예산을 두고 에이전트 루프를 멈춘다.

도구가 계속 호출되는 상황을 가정해, 예산 초과 시 안전하게 종료되는지 확인한다.
"""

from hublab import llm

TOOLS = [
    {
        "name": "search_docs",
        "description": "문서를 검색한다.",
        "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    }
]


def search_docs(query):
    return [{"id": "d1", "text": f"{query} 관련 문서"}]


def always_search(messages):
    return {"tool": "search_docs", "input": {"query": "같은 질의"}}


def run(question, max_steps=3, token_budget=120):
    messages = [{"role": "user", "content": question}]
    used_tokens = 0
    calls = 0
    for step in range(max_steps):
        r = llm.chat(messages, tools=TOOLS, mock=always_search)
        used_tokens += r.usage.get("input_tokens", 0) + r.usage.get("output_tokens", 0)
        calls += len(r.tool_calls)
        print(f"  step {step + 1}: tool_calls={len(r.tool_calls)} tokens={used_tokens}")
        if used_tokens > token_budget:
            return "토큰 예산 초과", calls, used_tokens
        if not r.tool_calls:
            return r.text, calls, used_tokens
        messages.append(r.to_message())
        for call in r.tool_calls:
            messages.append(llm.tool_result(call, search_docs(**call.input)))
    return "스텝 예산 초과", calls, used_tokens


print("[1] 예산 안에서 종료")
answer, calls, tokens = run("질문", max_steps=3, token_budget=10000)
print(f"  결과={answer!r} calls={calls} tokens={tokens}")

print("\n[2] 토큰 예산이 작을 때")
answer, calls, tokens = run("질문", max_steps=3, token_budget=10)
print(f"  결과={answer!r} calls={calls} tokens={tokens}")

print("\n[3] 스텝 예산이 작을 때")
answer, calls, tokens = run("질문", max_steps=1, token_budget=10000)
print(f"  결과={answer!r} calls={calls} tokens={tokens}")

print("\n[4] 읽을 것")
print("  - 예산 초과 시 빈 답을 만들지 말고, 지금까지의 근거로 답하거나 한계를 밝힌다.")
print("  - 같은 질의 반복은 별도로 탐지해 차단한다.")
print("  - 토큰 사용량은 모델 응답의 usage 를 누적해 계산한다.")
print("  - 예산 값은 실제 트래픽의 p95 비용을 보고 조정한다.")
