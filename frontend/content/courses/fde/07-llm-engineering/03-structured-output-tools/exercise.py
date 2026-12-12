"""과제: 스키마 검증 루프와 도구 호출 루프를 완성하세요.

한빛물류 정산 자동화의 두 가지 핵심 루프를 구현합니다.

1. extract_invoice(document, mock=None) -> Invoice
   - messages = [{"role": "user", "content": f"<document>\\n{document}\\n</document>"}] 로 시작합니다.
   - 최대 MAX_ATTEMPTS(3)회까지 llm.chat(messages, system=SYSTEM, json_schema=SCHEMA, mock=mock) 을 호출합니다.
   - 응답의 data(없으면 text 를 json.loads)를 Invoice.model_validate 로 검증합니다.
   - 성공하면 Invoice 를 반환합니다.
   - ValidationError/JSONDecodeError 가 나면:
       a) 응답을 messages 에 assistant 메시지로 붙이고(response.to_message()),
       b) 검증 오류 내용을 담은 user 메시지를 붙인 뒤 다시 시도합니다.
   - 모든 시도가 실패하면 ValueError 를 냅니다.

2. run_tool_loop(question, tools=TOOLS, max_steps=3, mock=None) -> dict
   - messages = [{"role": "user", "content": question}] 로 시작합니다.
   - 최대 max_steps 회 반복합니다.
   - llm.chat(messages, system=TOOL_SYSTEM, tools=tools, mock=mock) 호출.
   - tool_calls 가 없으면 {"answer": response.text, "trace": trace, "stopped": "end_turn"} 반환.
   - tool_calls 가 있으면 응답을 messages 에 assistant 로 붙이고, 각 호출을 실행합니다.
       * REGISTRY 에 있는 도구면 실행 결과를 llm.tool_result(call, 결과) 로 붙이고 trace 에
         {"name": 이름, "input": 인자, "ok": True, "result": 결과} 를 추가합니다.
       * 없거나 실행 중 예외가 나면 llm.tool_result(call, f"오류: {e}", is_error=True) 를 붙이고
         trace 에 {"name": 이름, "input": 인자, "ok": False, "result": str(e)} 를 추가합니다.
   - max_steps 를 다 쓰면 {"answer": None, "trace": trace, "stopped": "max_steps"} 반환.

실행: python exercise.py
정답: solution.py
"""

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
    # TODO 1: 호출 → 검증 → 오류 피드백 → 제한된 재시도
    return Invoice(invoice_no="HB-0000-0000", total_krw=1, due_date=date(2026, 1, 1))


def run_tool_loop(question: str, tools: list[dict] = TOOLS, max_steps: int = 3, mock=None) -> dict:
    # TODO 2: tool_use → 실행 → tool_result → 최종 답변
    return {"answer": None, "trace": [], "stopped": "end_turn"}


if __name__ == "__main__":
    try:
        good = {"data": {"invoice_no": "HB-2026-0042", "total_krw": 1250000, "due_date": "2026-12-31", "items": [{"name": "모니터", "qty": 2}]}}
        invoice = extract_invoice("합계 1,250,000원, 납기 2026-12-31", mock=good)
        assert invoice.total_krw == 1250000 and invoice.due_date.isoformat() == "2026-12-31", "첫 응답이 유효하면 그대로 반환해야 합니다"
        assert invoice.items[0].qty == 2

        bad = {"data": {"invoice_no": "HB-2026-0042", "total_krw": "1,250,000", "due_date": "2026-13-40"}}
        repaired = extract_invoice("합계 1,250,000원", mock=[bad, good])
        assert repaired.total_krw == 1250000, "검증 오류를 되돌려 재시도하면 두 번째 응답을 받아야 합니다"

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
        assert result["stopped"] == "end_turn" and len(result["trace"]) == 1, "도구 1회 호출 후 종료되어야 합니다"
        assert result["trace"][0]["ok"] is True and result["trace"][0]["name"] == "get_order_status"
        assert "인천 허브" in result["answer"], "최종 답변에는 도구 결과를 반영해야 합니다"

        failed = run_tool_loop(
            "HB-9999 조회해 주세요",
            mock=[{"tool": "get_order_status", "input": {"order_id": "HB-9999"}}, "주문을 찾지 못했습니다."],
        )
        assert failed["trace"][0]["ok"] is False, "도구 실패는 trace 에 실패로 남아야 합니다"
        assert failed["stopped"] == "end_turn" and failed["answer"], "도구 실패 후에도 모델이 최종 답변을 해야 합니다"

        limited = run_tool_loop("계속 조회해 주세요", max_steps=2, mock=[{"tool": "get_order_status", "input": {"order_id": "HB-8001"}}])
        assert limited["stopped"] == "max_steps", "max_steps 를 넘기면 중단해야 합니다"
        assert len(limited["trace"]) == 2, "max_steps 만큼만 도구를 실행해야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
