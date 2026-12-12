"""LLM에게 JSON 스키마로 트리플을 추출시키고 근거를 함께 보관한다.

Mock 모드에서는 지정한 데이터가 그대로 돌아온다. 실제 키가 있으면 같은 스키마로
진짜 모델이 응답하므로, 예제의 구조는 그대로 재사용할 수 있다.
"""

from hublab import llm

TEXT = """대성전자는 한빛마켓에 부품 BR-7을 공급한다.
부품 BR-7은 충전기 X200에 사용된다. 충전기 X200은 전원 카테고리에 속한다."""

SCHEMA = {
    "type": "object",
    "properties": {
        "triples": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "subject": {"type": "string"},
                    "subject_type": {"enum": ["Supplier", "Part", "Product", "Category"]},
                    "relation": {"enum": ["SUPPLIES", "USES", "IN_CATEGORY"]},
                    "object": {"type": "string"},
                    "object_type": {"enum": ["Supplier", "Part", "Product", "Category"]},
                    "evidence": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["subject", "relation", "object", "evidence", "confidence"],
            },
        }
    },
    "required": ["triples"],
}

MOCK = {
    "data": {
        "triples": [
            {
                "subject": "대성전자",
                "subject_type": "Supplier",
                "relation": "SUPPLIES",
                "object": "부품 BR-7",
                "object_type": "Part",
                "evidence": "대성전자는 한빛마켓에 부품 BR-7을 공급한다.",
                "confidence": 0.93,
            },
            {
                "subject": "충전기 X200",
                "subject_type": "Product",
                "relation": "USES",
                "object": "부품 BR-7",
                "object_type": "Part",
                "evidence": "부품 BR-7은 충전기 X200에 사용된다.",
                "confidence": 0.9,
            },
            {
                "subject": "충전기 X200",
                "subject_type": "Product",
                "relation": "IN_CATEGORY",
                "object": "전원",
                "object_type": "Category",
                "evidence": "충전기 X200은 전원 카테고리에 속한다.",
                "confidence": 0.88,
            },
        ]
    }
}

r = llm.chat(
    f"다음 문서에서 트리플을 추출해라.\n\n{TEXT}",
    system="문서에 근거한 트리플만 추출한다. 근거 문장을 반드시 포함한다.",
    json_schema=SCHEMA,
    mock=MOCK,
)

triples = r.data["triples"]

print("[1] 추출된 트리플")
for t in triples:
    print(f"  ({t['subject']})-[:{t['relation']}]->({t['object']})  conf={t['confidence']}")

print("\n[2] 근거 문장")
for t in triples:
    print(f"  - {t['evidence']}")

print("\n[3] 적재 전에 확인할 것")
for t in triples:
    if not t.get("evidence"):
        print(f"  거부: 근거 없음 — {t['subject']} {t['relation']} {t['object']}")
    elif t["confidence"] < 0.6:
        print(f"  검토: 신뢰도 낮음 — {t['subject']} {t['relation']} {t['object']}")
    else:
        print(f"  통과: {t['subject']} {t['relation']} {t['object']}")

print("\n[읽을 것]")
print("  - 스키마가 허용 유형을 제한하므로 자유 형식 추출보다 검증이 쉽다.")
print("  - 근거 문장이 없으면 나중에 사실 여부를 확인할 수 없다.")
print("  - 같은 사실이 여러 문서에서 나올 수 있으므로 출처는 집합으로 관리한다.")
