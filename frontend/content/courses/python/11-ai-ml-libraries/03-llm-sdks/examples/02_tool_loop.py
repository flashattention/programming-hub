"""예제 2: 도구 호출 루프 (Mock 대화 시나리오)"""

from hublab import llm

TOOLS = [
    {
        "name": "lookup_order",
        "description": "주문 ID로 주문 상태를 조회한다",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    }
]

MOCK_STEPS = [
    {"tool": "lookup_order", "input": {"order_id": "ORD-100"}},
    "주문 ORD-100은 배송 중입니다.",
]


def lookup_order(order_id: str) -> dict:
    return {"order_id": order_id, "status": "배송 중", "carrier": "한빛택배"}


def run_agent(question: str, max_steps: int = 4) -> dict:
    messages = [{"role": "user", "content": question}]
    trace = []

    for _ in range(max_steps):
        response = llm.chat(messages, tools=TOOLS, mock=MOCK_STEPS)
        messages.append(response.to_message())

        if not response.tool_calls:
            return {"answer": response.text, "trace": trace}

        for call in response.tool_calls:
            print("모델이 요청한 도구:", call.name, call.input)
            result = lookup_order(**call.input)
            trace.append({"name": call.name, "input": call.input})
            messages.append(llm.tool_result(call, result))

    raise RuntimeError("도구 호출 상한을 넘었습니다")


def main() -> None:
    result = run_agent("ORD-100 주문 상태를 알려 줘")
    print("도구 호출 기록:", result["trace"])
    print("최종 답변:", result["answer"])

    assert result["trace"] == [{"name": "lookup_order", "input": {"order_id": "ORD-100"}}]
    assert "배송 중" in result["answer"]


if __name__ == "__main__":
    main()
