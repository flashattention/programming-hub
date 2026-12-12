"""관계 추출: 문장에서 (주체, 관계, 대상) 트리플을 만든다.

관계 추출은 개체 인식보다 어렵다. 두 개체가 문장에 있어도 관계가 없을 수 있고,
한 문장에 여러 관계가 있을 수 있다. 여기서는 패턴과 거리 제약을 함께 쓴다.
"""

import re

SENTENCES = [
    "김민수 고객이 주문 ORD-2026-00123의 환불을 요청했습니다.",
    "상담원 이지은이 주문 ORD-2026-00123을 배송 지연으로 처리했습니다.",
    "주문 ORD-2025-7788은 김민수 고객의 2025년 12월 주문입니다.",
    "환불은 아직 처리되지 않았습니다.",
]

PERSON_RE = re.compile(r"([가-힣]{2,4})\s*(?:고객|님)")
ORDER_RE = re.compile(r"(ORD-\d{4}-\d{4,6})")
STAFF_RE = re.compile(r"상담원\s*([가-힣]{2,4})")

# (관계 이름, 주체 추출, 대상 추출, 문장에 필요한 단서)
RULES = [
    ("REQUESTED_REFUND", "person", "order", ("환불", "요청")),
    ("HANDLED_BY", "order", "staff", ("처리",)),
    ("PLACED_BY", "order", "person", ("주문",)),
]


def extract_triples(sentence):
    person = PERSON_RE.search(sentence)
    staff = STAFF_RE.search(sentence)
    order = ORDER_RE.search(sentence)
    available = {
        "person": person.group(1) if person else None,
        "staff": staff.group(1) if staff else None,
        "order": order.group(1) if order else None,
    }
    triples = []
    for relation, subject_key, object_key, cues in RULES:
        subject = available[subject_key]
        obj = available[object_key]
        if subject and obj and all(cue in sentence for cue in cues):
            triples.append((subject, relation, obj))
    return triples


all_triples = []
for sentence in SENTENCES:
    triples = extract_triples(sentence)
    print(sentence)
    print("  →", triples or "추출 없음")
    all_triples.extend(triples)

print()
print("트리플 수:", len(all_triples))
print("관계별 개수:")
for relation in sorted({t[1] for t in all_triples}):
    print(f"  {relation}: {sum(1 for t in all_triples if t[1] == relation)}")

print()
print("주의:")
print("- '주문 ORD-...의 환불'에서 주체는 고객이지만 패턴은 문장 내 인물을 주체로 잡습니다.")
print("- 부정문('처리되지 않았습니다')을 긍정 관계로 오인하지 않도록 단서를 정교화해야 합니다.")
print("- 실제 시스템은 관계 분류 모델과 규칙을 결합하고, 사람이 검수할 후보를 남깁니다.")
