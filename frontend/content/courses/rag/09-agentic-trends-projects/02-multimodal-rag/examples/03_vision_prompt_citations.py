"""비전 LLM 답변에 페이지·표·행 인용을 붙이고, 인용을 원본과 대조해 검증한다."""

from hublab import llm

PAGES = {
    "p4": {
        "title": "2026 요금제",
        "table": [["연차", "월 요금"], ["1년차", "90,000"], ["3년차", "120,000"]],
    },
    "p5": {
        "title": "지원 정책",
        "table": [["항목", "내용"], ["지원 기간", "24개월"]],
    },
}

SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "page": {"type": "string"},
                    "table": {"type": "string"},
                    "row": {"type": "integer"},
                    "claim": {"type": "string"},
                },
                "required": ["page", "row", "claim"],
            },
        },
        "confidence": {"type": "number"},
    },
    "required": ["answer", "citations", "confidence"],
}

MOCK = {
    "data": {
        "answer": "3년차 월 요금은 120,000원입니다.",
        "citations": [
            {"page": "p4", "table": "2026 요금제", "row": 3, "claim": "3년차 월 요금 120,000원"}
        ],
        "confidence": 0.91,
    }
}

r = llm.chat(
    "p4 페이지를 보고 3년차 월 요금을 알려 줘.",
    system="표를 읽고 페이지·행을 인용한다. 표에 없는 값은 만들지 않는다.",
    json_schema=SCHEMA,
    mock=MOCK,
)
result = r.data

print("[1] 답변")
print(" ", result["answer"])

print("\n[2] 인용")
for cite in result["citations"]:
    print(f"  {cite['page']} / {cite.get('table')} / {cite['row']}행 — {cite['claim']}")

print("\n[3] 인용 검증")
for cite in result["citations"]:
    page = PAGES.get(cite["page"])
    if page is None:
        print(f"  ❌ 없는 페이지: {cite['page']}")
        continue
    row = cite["row"]
    if row < 1 or row > len(page["table"]):
        print(f"  ❌ 행 범위 밖: {row}")
        continue
    values = page["table"][row - 1]
    print(f"  ✅ {cite['page']} {row}행 값: {values}")
    if "120,000" not in values:
        print("  ⚠️ 인용한 행에 주장한 값이 없습니다. 답변을 신뢰하지 마세요.")

print("\n[4] 읽을 것")
print("  - 비전 LLM은 그럴듯한 표를 만들 수 있으므로 원본과 대조해야 한다.")
print("  - 인용에 페이지·표·행을 포함하면 검증과 UI 하이라이트가 쉬워진다.")
print("  - 검증 실패 시 답변을 '확인 필요'로 표시하거나 재생성한다.")
print("  - 표 셀 값은 문자열 그대로 비교하지 말고 숫자·단위를 정규화해 비교한다.")
