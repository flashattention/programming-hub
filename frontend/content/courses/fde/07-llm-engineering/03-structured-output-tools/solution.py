"""정답: 스키마 검증 루프와 도구 호출 루프"""

from __future__ import annotations

import json
from datetime import date

from pydantic import BaseModel, Field, ValidationError

from hublab import llm

SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_no": {"type": "string"},
        "total_krw": {"type": "integer"},
        "due_date": {"type": "string"},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "qty": {"type": "integer"}},
                "required": ["name", "qty"],
            },
        },
    },
    "required": ["invoice_no", "total_krw", "due_date"],
}


class Item(BaseModel):
    name: str = Field(min_length=1)
    qty: int = Field(gt=0)


class Invoice(BaseModel):
    invoice_no: str = Field(pattern=r"^HB-\d{4}-\d{4}$")
    total_krw: int = Field(gt=0)
    due_date: date
    items: list[Item] = Field(default_factory=list)


SYSTEM = "문서에서 인보이스 정보를 추출해 JSON 으로만 답합니다. 값을 추측하지 않습니다."
TOOL_SYSTEM = "한빛물류 배송 상담원입니다. 배송 상태는 반드시 도구로 확인합니다."

MAX_ATTEMPTS = 3

TOOLS = [
    {
        "name": "get_order_status",
        "description": "주문번호로 배송 상태와 마지막 이벤트를 조회한다.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    }
]

ORDERS = {
    "HB-8001": {"status": "배송 중", "last_event": "인천 허브 출발"},
    "HB-8002": {"status": "배송 완료", "last_event": "고객 수령"},
}


def get_order_status(order_id: str) -> dict:
    if order_id not in ORDERS:
        raise LookupError(f"{order_id} 주문이 없습니다")
    return {"order_id": order_id, **ORDERS[order_id]}


REGISTRY = {"get_order_status": get_order_status}


def extract_invoice(document: str, mock=None) -> Invoice:
    messages: list[dict] = [{"role": "user", "content": f"<document>\n{document}\n</document>"}]
    last_error: Exception | None = None

    for _ in range(MAX_ATTEMPTS):
        response = llm.chat(messages, system=SYSTEM, json_schema=SCHEMA, mock=mock)
        try:
            data = response.data if response.data is not None else json.loads(response.text)
            return Invoice.model_validate(data)
        except (ValidationError, json.JSONDecodeError) as error:
            last_error = error
            messages.append(response.to_message())
            messages.append({"role": "user", "content": f"아래 검증 오류를 고쳐 JSON 으로 다시 답하세요.\n{error}"})

    raise ValueError(f"{MAX_ATTEMPTS}회 시도 후에도 유효한 인보이스를 얻지 못했습니다: {last_error}")


def run_tool_loop(question: str, tools: list[dict] = TOOLS, max_steps: int = 3, mock=None) -> dict:
    messages: list[dict] = [{"role": "user", "content": question}]
    trace: list[dict] = []

    for _ in range(max_steps):
        response = llm.chat(messages, system=TOOL_SYSTEM, tools=tools, mock=mock)
        if not response.tool_calls:
            return {"answer": response.text, "trace": trace, "stopped": "end_turn"}

        messages.append(response.to_message())
        for call in response.tool_calls:
            try:
                if call.name not in REGISTRY:
                    raise KeyError(f"사용할 수 없는 도구입니다: {call.name}")
                result = REGISTRY[call.name](**call.input)
                messages.append(llm.tool_result(call, result))
                trace.append({"name": call.name, "input": call.input, "ok": True, "result": result})
            except Exception as error:
                messages.append(llm.tool_result(call, f"오류: {error}", is_error=True))
                trace.append({"name": call.name, "input": call.input, "ok": False, "result": str(error)})

    return {"answer": None, "trace": trace, "stopped": "max_steps"}


if __name__ == "__main__":
    good = {"data": {"invoice_no": "HB-2026-0042", "total_krw": 1250000, "due_date": "2026-12-31", "items": [{"name": "모니터", "qty": 2}]}}
    invoice = extract_invoice("합계 1,250,000원, 납기 2026-12-31", mock=good)
    assert invoice.total_krw == 1250000 and invoice.due_date.isoformat() == "2026-12-31"
    assert invoice.items[0].qty == 2

    bad = {"data": {"invoice_no": "HB-2026-0042", "total_krw": "1,250,000", "due_date": "2026-13-40"}}
    repaired = extract_invoice("합계 1,250,000원", mock=[bad, good])
    assert repaired.total_krw == 1250000

    try:
        extract_invoice("문서", mock=[bad])
    except ValueError:
        pass
    else:
        raise AssertionError("모든 시도가 실패하면 ValueError 를 내야 합니다")

    result = run_tool_loop(
        "HB-8001 어디쯤인가요?",
        mock=[{"tool": "get_order_status", "input": {"order_id": "HB-8001"}}, "HB-8001은 인천 허브를 출발했습니다."],
    )
    assert result["stopped"] == "end_turn" and len(result["trace"]) == 1
    assert result["trace"][0]["ok"] is True and result["trace"][0]["name"] == "get_order_status"
    assert "인천 허브" in result["answer"]

    failed = run_tool_loop(
        "HB-9999 조회해 주세요",
        mock=[{"tool": "get_order_status", "input": {"order_id": "HB-9999"}}, "주문을 찾지 못했습니다."],
    )
    assert failed["trace"][0]["ok"] is False
    assert failed["stopped"] == "end_turn" and failed["answer"]

    limited = run_tool_loop("계속 조회해 주세요", max_steps=2, mock=[{"tool": "get_order_status", "input": {"order_id": "HB-8001"}}])
    assert limited["stopped"] == "max_steps"
    assert len(limited["trace"]) == 2

    print("✅ 모든 테스트 통과!")
