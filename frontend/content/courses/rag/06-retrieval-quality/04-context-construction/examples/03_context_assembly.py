"""컨텍스트 조립 — 순서, 인용 ID, 매핑 검증.

선택된 청크를 앞뒤 분산으로 배치하고 [1], [2] 번호를 붙인다.
번호와 원문 ID 매핑을 따로 보관해 생성 후 인용을 검증한다.
"""

CHUNKS = [
    {"id": "doc-101#c2", "title": "반품 정책", "text": "반품은 수령 후 7일 이내에 신청할 수 있습니다."},
    {"id": "doc-204#c0", "title": "환불 처리 안내", "text": "환불은 검수 완료 후 영업일 기준 3일 이내에 처리됩니다."},
    {"id": "doc-101#c4", "title": "반품 정책", "text": "반품 배송비는 왕복 6,000원입니다."},
    {"id": "doc-310#c1", "title": "교환 안내", "text": "교환은 14일 이내에 다른 옵션으로 가능합니다."},
]


def arrange_edges(chunks):
    if len(chunks) <= 2:
        return list(chunks)
    return [chunks[0]] + list(chunks[2:]) + [chunks[1]]


def format_context(chunks):
    text_parts, mapping = [], {}
    for number, chunk in enumerate(chunks, start=1):
        mapping[number] = chunk["id"]
        text_parts.append(
            f"[{number}] source={chunk['id']} title={chunk['title']}\n{chunk['text']}"
        )
    return "\n\n".join(text_parts), mapping


ordered = arrange_edges(CHUNKS)
context, mapping = format_context(ordered)
print("[1] 조립된 컨텍스트")
print(context)

print("\n[2] 인용 번호 → 원문 ID")
for number, source_id in mapping.items():
    print(f"  [{number}] → {source_id}")

answer = "반품은 7일 이내에 신청할 수 있고 [1], 환불은 영업일 기준 3일 이내에 처리됩니다 [2]."
print("\n[3] 답변:", answer)

import re

cited = [int(n) for n in re.findall(r"\[(\d+)\]", answer)]
invalid = [n for n in cited if n not in mapping]
print("  인용 번호:", cited)
print("  매핑:", {n: mapping.get(n) for n in cited})
print("  유효하지 않은 인용:", invalid)

print("""
[읽을 것]
 - 가장 관련 있는 근거를 [1]로 앞에, 두 번째를 마지막에 배치해 중간 편향을 줄인다.
 - [n] 은 이 요청에서만 유효하다. 원문 ID 는 별도 매핑으로 안정적으로 유지한다.
 - 생성 후 인용 번호가 컨텍스트에 실제로 있는지 검사한다. 없는 번호는 환각 인용이다.
 - 번호만 맞아도 내용이 주장을 뒷받침하는지는 별도 검증이 필요하다.
 - 사용자에게는 원문 제목·링크·수정일을 함께 보여 주는 것이 좋다.""")
