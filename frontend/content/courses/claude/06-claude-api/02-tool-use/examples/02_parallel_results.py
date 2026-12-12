"""병렬 도구 호출의 결과를 한 user 메시지에 모으는 예제."""

import json

response = {
    "role": "assistant",
    "content": [
        {"type": "text", "text": "주문과 고객을 함께 확인하겠습니다."},
        {"type": "tool_use", "id": "t1", "name": "lookup_order", "input": {"order_id": "1024"}},
        {"type": "tool_use", "id": "t2", "name": "lookup_customer", "input": {"customer_id": "c9"}},
    ],
    "stop_reason": "tool_use",
}

orders = {"1024": "배송 중"}
customers = {"c9": "김철수 / VIP"}


def run(name: str, args: dict) -> str:
    if name == "lookup_order":
        return orders[args["order_id"]]
    if name == "lookup_customer":
        return customers[args["customer_id"]]
    raise KeyError(name)


results = []
for block in response["content"]:
    if block["type"] != "tool_use":
        continue
    try:
        content = run(block["name"], block["input"])
        is_error = False
    except Exception as exc:  # noqa: BLE001
        content = f"실행 실패: {exc}"
        is_error = True
    results.append(
        {"type": "tool_result", "tool_use_id": block["id"], "content": content, "is_error": is_error}
    )

messages = [
    {"role": "assistant", "content": response["content"]},
    {"role": "user", "content": results},
]

print("tool_use 개수:", sum(1 for b in response["content"] if b["type"] == "tool_use"))
print("tool_result 개수:", len(messages[1]["content"]))
print(json.dumps(messages[1], ensure_ascii=False, indent=2))
print()
print("병렬 결과는 반드시 한 user 메시지에 모읍니다. 결과마다 user 메시지를 만들면 안 됩니다.")
print("쓰기 도구는 병렬 실행 시 순서·부작용을 확인하고, 필요하면 disable_parallel_tool_use 를 씁니다.")
