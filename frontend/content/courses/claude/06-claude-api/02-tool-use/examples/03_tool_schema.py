"""도구 정의를 검사하는 작은 린터."""

import json
import re

NAME_RX = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

tools = [
    {
        "name": "lookup_order",
        "description": "주문 ID로 배송 상태를 조회한다",
        "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "refund order",
        "description": "",
        "input_schema": {"type": "array"},
    },
    {
        "name": "lookup_order",
        "description": "중복 이름",
        "input_schema": {"type": "object"},
    },
]


def problems(tools: list[dict]) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for i, tool in enumerate(tools):
        name = tool.get("name", "")
        if not NAME_RX.fullmatch(str(name)):
            found.append(f"tools[{i}]: 이름 형식이 잘못됨 ({name!r})")
        if name in seen:
            found.append(f"tools[{i}]: 이름 중복 ({name})")
        seen.add(name)
        if not str(tool.get("description", "")).strip():
            found.append(f"tools[{i}]: 설명이 비어 있음")
        schema = tool.get("input_schema")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            found.append(f"tools[{i}]: input_schema.type 이 object 가 아님")
    return found


issues = problems(tools)
print("검사할 도구 수:", len(tools))
if issues:
    print("문제:")
    for issue in issues:
        print(" -", issue)
else:
    print("문제 없음")
print()
print("좋은 도구 정의 예시:")
print(json.dumps(tools[0], ensure_ascii=False, indent=2))
