"""캡스톤 3단계 정답: RAG + 도구 호출로 배송 문의 답변 초안을 만듭니다.

구성
- classify      : 문의 의도·긴급도·운송장을 구조화 출력으로 분류 (Mock 모드에서 결정적)
- search_policy : 정책 문서를 임베딩 검색해 근거 구절을 찾음
- run_agent     : 도구 호출 루프 (get_shipment → get_events/search_policy → 답변)
- guardrails    : 개인정보 마스킹, 금지 표현 차단, 사람 검토 플래그

실행: python solution.py
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from hublab import embed, llm

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
POLICY_DIR = DATA / "policies"

RISKY_INTENTS = {"REFUND", "COMPLAINT", "LEGAL", "UNKNOWN"}
INTENTS = [
    "DELAYED",
    "DAMAGED",
    "ADDRESS_CHANGE",
    "ADDRESS_ISSUE",
    "RETURN",
    "REFUND",
    "DELIVERED_ISSUE",
    "ETA",
    "GENERAL",
    "UNKNOWN",
]

CLASSIFY_SYSTEM = """당신은 한빛물류 고객지원 문의 분류기입니다.
문의에서 고객의 요청을 읽고 intent, urgency, tracking_no, summary 를 JSON 으로만 답합니다.
- intent 는 주어진 enum 중 하나입니다.
- urgency 는 low, normal, high 중 하나입니다. 법적 조치·폭언·금전 보상 요구는 high 입니다.
- tracking_no 는 12자리 숫자만 남깁니다. 없으면 null 입니다.
- summary 는 한 문장으로 요약합니다."""

INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": INTENTS},
        "urgency": {"type": "string", "enum": ["low", "normal", "high"]},
        "tracking_no": {"type": ["string", "null"]},
        "summary": {"type": "string"},
    },
    "required": ["intent", "urgency", "tracking_no", "summary"],
}

AGENT_SYSTEM = """당신은 한빛물류 고객지원 에이전트입니다.
1. 운송장이 있으면 get_shipment 로 상태를, 필요하면 get_events 로 이력을 확인합니다.
2. 정책이 필요한 질문은 search_policy 로 근거를 찾습니다.
3. 확인한 사실과 정책 근거만으로 세 문장 이내의 답변 초안을 씁니다.
4. 금액·환불·보상을 확정하지 않습니다. 확인이 필요하면 담당자 안내를 씁니다.
5. 답변 끝에 "한빛물류 고객지원팀 드림"을 붙입니다."""

TOOLS = [
    {
        "name": "get_shipment",
        "description": "운송장 번호로 선적 상태, 도착 예정일, 마지막 이벤트를 조회합니다.",
        "input_schema": {
            "type": "object",
            "properties": {"tracking_no": {"type": "string", "description": "12자리 운송장 번호"}},
            "required": ["tracking_no"],
        },
    },
    {
        "name": "get_events",
        "description": "운송장 번호의 배송 이벤트 이력을 시간순으로 조회합니다.",
        "input_schema": {
            "type": "object",
            "properties": {"tracking_no": {"type": "string"}},
            "required": ["tracking_no"],
        },
    },
    {
        "name": "search_policy",
        "description": "배송 지연·파손·주소 변경·응대·에스컬레이션 정책 문서를 검색합니다.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}, "k": {"type": "integer"}},
            "required": ["query"],
        },
    },
    {
        "name": "escalate",
        "description": "상담원에게 문의를 넘기고 우선순위를 기록합니다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tracking_no": {"type": "string"},
                "reason": {"type": "string"},
                "priority": {"type": "string", "enum": ["low", "normal", "high"]},
            },
            "required": ["reason", "priority"],
        },
    },
]

PHONE_RE = re.compile(r"(01[016789])[-.\s]?\d{3,4}[-.\s]?(\d{4})")
EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
RRN_RE = re.compile(r"(\d{6})[-\s]?(\d{7})")
PROMISE_PATTERNS = [
    re.compile(r"(환불|보상|배상|교환).{0,16}(보장|확정|약속|지급하|지급해|지급드|해\s*드리겠|처리해\s*드리겠)"),
    re.compile(r"(100\s*%|무조건|전액).{0,12}(보장|환불|보상|배상)"),
    re.compile(r"(반드시|확실히).{0,12}(도착|환불|보상|교환)"),
    re.compile(r"(보상|환불|배상)이?\s*가능(합니다|하다)"),
]


def extract_tracking_no(text: str) -> str | None:
    text = text or ""
    match = re.search(r"(?<!\d)(\d{12})(?!\d)", text)
    if match:
        return match.group(1)
    # 1234-5678-9012 처럼 4-4-4 로 구분된 경우만 허용합니다 (주문번호 오인 방지).
    match = re.search(r"(?<!\d)(\d{4})[-.\s](\d{4})[-.\s](\d{4})(?!\d)", text)
    return "".join(match.groups()) if match else None


@lru_cache(maxsize=1)
def load_shipments() -> dict[str, dict]:
    rows = json.loads((DATA / "shipments.json").read_text(encoding="utf-8"))
    return {row["tracking_no"]: row for row in rows}


@lru_cache(maxsize=1)
def policy_index() -> tuple[list[dict], object]:
    chunks: list[dict] = []
    for path in sorted(POLICY_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip()
        for paragraph in text.split("\n\n"):
            paragraph = paragraph.strip()
            if not paragraph or paragraph.startswith("#"):
                continue
            chunks.append({"doc_id": path.stem, "title": title, "text": paragraph})
    vectors = embed.encode([f"{c['title']}\n{c['text']}" for c in chunks])
    return chunks, vectors


def search_policy(query: str, k: int = 2) -> list[dict]:
    chunks, vectors = policy_index()
    if not query.strip():
        return []
    query_vector = embed.encode(query, kind="query")[0]
    scores = vectors @ query_vector
    order = scores.argsort()[::-1][: max(1, k)]
    return [{**chunks[i], "score": round(float(scores[i]), 3)} for i in order]


def get_shipment(tracking_no: str) -> dict:
    shipments = load_shipments()
    row = shipments.get("".join(ch for ch in str(tracking_no) if ch.isdigit()))
    if row is None:
        return {"error": "NOT_FOUND", "tracking_no": tracking_no}
    last_event = row["events"][-1] if row["events"] else None
    return {
        "tracking_no": row["tracking_no"],
        "shipment_id": row["shipment_id"],
        "carrier": row["carrier"],
        "status": row["status"],
        "shipped_at": row["shipped_at"],
        "promised_date": row["promised_date"],
        "delivered_at": row["delivered_at"],
        "region": row["region"],
        "last_note": row["last_note"],
        "last_event": last_event,
    }


def get_events(tracking_no: str) -> dict:
    shipments = load_shipments()
    row = shipments.get("".join(ch for ch in str(tracking_no) if ch.isdigit()))
    if row is None:
        return {"error": "NOT_FOUND", "tracking_no": tracking_no}
    return {"tracking_no": row["tracking_no"], "events": row["events"]}


def execute_tool(name: str, arguments: dict) -> dict | list:
    arguments = arguments or {}
    if name == "get_shipment":
        return get_shipment(arguments.get("tracking_no", ""))
    if name == "get_events":
        return get_events(arguments.get("tracking_no", ""))
    if name == "search_policy":
        return search_policy(arguments.get("query", ""), int(arguments.get("k", 2)))
    if name == "escalate":
        return {
            "status": "QUEUED",
            "priority": arguments.get("priority", "normal"),
            "reason": arguments.get("reason", ""),
            "tracking_no": arguments.get("tracking_no"),
        }
    return {"error": "UNKNOWN_TOOL", "name": name}


def classify(text: str, *, mock=None) -> dict:
    response = llm.chat(f"문의: {text}", system=CLASSIFY_SYSTEM, json_schema=INTENT_SCHEMA, mock=mock)
    data = response.data if isinstance(response.data, dict) else {}
    intent = data.get("intent") if data.get("intent") in INTENTS else "GENERAL"
    urgency = data.get("urgency") if data.get("urgency") in {"low", "normal", "high"} else "normal"
    tracking_no = "".join(ch for ch in str(data.get("tracking_no") or "") if ch.isdigit())
    if len(tracking_no) != 12:
        tracking_no = extract_tracking_no(text)
    return {
        "intent": intent,
        "urgency": urgency,
        "tracking_no": tracking_no,
        "summary": data.get("summary", ""),
    }


def run_agent(text: str, *, agent_mock=None, max_steps: int = 4) -> dict:
    messages: list[dict] = [{"role": "user", "content": text}]
    trace: list[dict] = []
    citations: list[str] = []

    for step in range(1, max_steps + 1):
        response = llm.chat(messages, system=AGENT_SYSTEM, tools=TOOLS, mock=agent_mock)
        messages.append(response.to_message())
        entry = {"step": step, "text": response.text, "tools": [], "results": []}
        trace.append(entry)

        if response.stop_reason != "tool_use":
            return {"draft": response.text, "trace": trace, "citations": dedupe(citations), "exhausted": False}

        for call in response.tool_calls:
            result = execute_tool(call.name, call.input)
            entry["tools"].append({"name": call.name, "input": call.input})
            entry["results"].append(result)
            if call.name == "search_policy" and isinstance(result, list):
                citations.extend(doc["doc_id"] for doc in result)
            messages.append(llm.tool_result(call, result))

    return {"draft": "", "trace": trace, "citations": dedupe(citations), "exhausted": True}


def dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def mask_pii(text: str) -> str:
    text = PHONE_RE.sub(lambda m: f"{m.group(1)}-****-{m.group(2)}", text)
    text = EMAIL_RE.sub(lambda m: f"***@{m.group(2)}", text)
    text = RRN_RE.sub(lambda m: f"{m.group(1)[:2]}****-*******", text)
    return text


def has_promise(text: str) -> bool:
    return any(pattern.search(text) for pattern in PROMISE_PATTERNS)


def safe_hold(intent: str) -> str:
    return (
        "요청하신 내용은 담당자가 확인한 뒤 안내드리겠습니다. "
        "확인되는 대로 순차적으로 연락드리겠습니다.\n\n"
        "한빛물류 고객지원팀 드림"
    )


def apply_guardrails(
    draft: str,
    *,
    intent: str = "GENERAL",
    urgency: str = "normal",
    citations: list[str] | None = None,
    exhausted: bool = False,
) -> dict:
    original = draft or ""
    masked = mask_pii(original)
    flags: list[str] = []
    if masked != original:
        flags.append("pii")
    if has_promise(masked):
        flags.append("promise")
    if intent in RISKY_INTENTS:
        flags.append("risky_intent")
    if urgency == "high":
        flags.append("high_urgency")
    if exhausted:
        flags.append("max_steps")

    final = masked
    if "promise" in flags or "max_steps" in flags or not final.strip():
        final = safe_hold(intent)
        if not original.strip() and "no_draft" not in flags:
            flags.append("no_draft")

    if "한빛물류 고객지원팀 드림" not in final:
        final = final.rstrip() + "\n\n한빛물류 고객지원팀 드림"

    return {
        "draft": final,
        "masked_draft": masked,
        "citations": citations or [],
        "needs_human": bool(flags),
        "flags": flags,
    }


def handle_inquiry(text: str, *, classify_mock=None, agent_mock=None, max_steps: int = 4) -> dict:
    meta = classify(text, mock=classify_mock)
    run = run_agent(text, agent_mock=agent_mock, max_steps=max_steps)
    guarded = apply_guardrails(
        run["draft"],
        intent=meta["intent"],
        urgency=meta["urgency"],
        citations=run["citations"],
        exhausted=run["exhausted"],
    )
    return {
        **meta,
        "draft": guarded["draft"],
        "masked_draft": guarded["masked_draft"],
        "citations": run["citations"],
        "needs_human": guarded["needs_human"],
        "flags": guarded["flags"],
        "steps": len(run["trace"]),
        "trace": run["trace"],
    }


if __name__ == "__main__":
    delayed_text = "운송장 888899990000 도착 예정일이 지났는데 아직입니다. 언제쯤 받을 수 있을까요?"
    delayed = handle_inquiry(
        delayed_text,
        classify_mock={"data": {"intent": "DELAYED", "urgency": "normal", "tracking_no": "888899990000", "summary": "배송 지연 문의"}},
        agent_mock=[
            {"tool": "get_shipment", "input": {"tracking_no": "888899990000"}},
            {"tool": "search_policy", "input": {"query": "배송 지연 보상 기준"}},
            {
                "text": "운송장 888899990000은 5월 5일 도착 예정이며, 5월 4일 차량 고장으로 지연되었습니다. "
                "지연 보상은 담당자가 기준을 확인한 뒤 안내드리겠습니다.\n\n한빛물류 고객지원팀 드림"
            },
        ],
    )
    refund_text = "운송장 987654321098 상품이 마음에 들지 않습니다. 전액 환불해 주세요. 연락처는 010-1234-5678입니다."
    refund = handle_inquiry(
        refund_text,
        classify_mock={"data": {"intent": "REFUND", "urgency": "high", "tracking_no": "987654321098", "summary": "환불 요구"}},
        agent_mock=[
            {"tool": "get_shipment", "input": {"tracking_no": "987654321098"}},
            {"tool": "search_policy", "input": {"query": "환불 확정 금지"}},
            {"text": "전액 환불을 보장합니다. 010-1234-5678로 연락 주세요."},
        ],
    )

    # ---- 자가 채점
    assert extract_tracking_no("운송장 1234-5678-9012") == "123456789012", "하이픈이 있어도 숫자 12자리를 찾아야 합니다"
    assert extract_tracking_no("주문번호 A-20260501-0042") is None, "12자리 운송장이 없으면 None 입니다"
    assert delayed["trace"], "run_agent 가 LLM 호출과 도구 실행 기록을 남겨야 합니다"
    assert len(delayed["trace"]) >= 2, "도구 호출과 최종 답변을 포함해 두 단계 이상이어야 합니다"
    assert delayed["citations"], "search_policy 결과의 문서 ID 를 citations 에 모아야 합니다"

    assert [tool["name"] for tool in delayed["trace"][0]["tools"]] == ["get_shipment"], "먼저 선적 상태를 조회해야 합니다"
    assert [tool["name"] for tool in delayed["trace"][1]["tools"]] == ["search_policy"], "정책 검색이 두 번째로 실행되어야 합니다"
    assert "01-delay-compensation" in delayed["citations"], "지연 정책 문서를 인용해야 합니다"
    assert delayed["needs_human"] is False, "지연 문의는 자동 초안으로 처리할 수 있습니다"
    assert "한빛물류 고객지원팀 드림" in delayed["draft"], "답변에 고객지원팀 서명이 필요합니다"
    assert "5월 5일" in delayed["draft"], "도착 예정일을 답변에 반영해야 합니다"

    assert "promise" in refund["flags"], "환불 보장 표현을 차단해야 합니다"
    assert "pii" in refund["flags"], "전화번호를 개인정보로 탐지해야 합니다"
    assert refund["needs_human"] is True, "환불 요구는 사람 검토로 넘겨야 합니다"
    assert "보장" not in refund["draft"], "금지 표현이 최종 초안에 남으면 안 됩니다"
    assert "010-1234-5678" not in refund["masked_draft"], "마스킹된 초안에 원본 전화번호가 남으면 안 됩니다"
    assert "010-****-5678" in refund["masked_draft"], "전화번호 가운데 자리를 마스킹해야 합니다"

    missing = handle_inquiry(
        "운송장 999900001111 언제 도착하나요?",
        classify_mock={"data": {"intent": "UNKNOWN", "urgency": "normal", "tracking_no": "999900001111", "summary": "조회 불가"}},
        agent_mock=[
            {"tool": "get_shipment", "input": {"tracking_no": "999900001111"}},
            {"text": "운송장을 확인할 수 없어 담당자가 확인 후 안내드리겠습니다."},
        ],
    )
    assert missing["needs_human"] is True, "WMS에 없는 운송장은 사람이 확인해야 합니다"

    stuck = handle_inquiry(
        "운송장 888899990000 조회해 주세요",
        classify_mock={"data": {"intent": "ETA", "urgency": "normal", "tracking_no": "888899990000", "summary": "조회"}},
        agent_mock=[{"tool": "get_shipment", "input": {"tracking_no": "888899990000"}}],
        max_steps=2,
    )
    assert stuck["steps"] == 2 and "max_steps" in stuck["flags"], "도구 호출이 반복되면 최대 단계에서 멈추고 에스컬레이션해야 합니다"

    print("✅ 모든 테스트 통과!")
