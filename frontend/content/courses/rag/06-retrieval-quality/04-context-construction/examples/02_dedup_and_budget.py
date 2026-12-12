"""근접 중복 제거와 토큰 예산 배치.

Jaccard 유사도로 중복을 걸러내고, 문서당 청크 수를 제한하고,
토큰 예산 안에서 앞에서부터 채운다.
"""

CHUNKS = [
    {"id": "a1", "doc": "doc-A", "tokens": ["반품", "7일", "이내", "신청"]},
    {"id": "a2", "doc": "doc-A", "tokens": ["반품", "7일", "이내", "신청", "가능"]},
    {"id": "a3", "doc": "doc-A", "tokens": ["반품", "배송비", "6000원", "왕복"]},
    {"id": "b1", "doc": "doc-B", "tokens": ["환불", "검수", "3일", "처리"]},
    {"id": "b2", "doc": "doc-B", "tokens": ["환불", "검수", "3일", "처리", "영업일"]},
    {"id": "c1", "doc": "doc-C", "tokens": ["교환", "14일", "다른", "옵션"]},
    {"id": "d1", "doc": "doc-D", "tokens": ["배송", "2일", "도착"]},
]


def jaccard(a, b):
    sa, sb = set(a), set(b)
    return len(sa & sb) / max(len(sa | sb), 1)


def dedupe(chunks, threshold=0.8):
    kept = []
    for chunk in chunks:
        if all(jaccard(chunk["tokens"], k["tokens"]) < threshold for k in kept):
            kept.append(chunk)
    return kept


def select(chunks, budget, max_per_doc=2):
    per_doc: dict[str, int] = {}
    picked, used_tokens = [], 0
    for chunk in chunks:
        if per_doc.get(chunk["doc"], 0) >= max_per_doc:
            continue
        cost = len(chunk["tokens"])
        if used_tokens + cost > budget:
            continue
        picked.append(chunk)
        per_doc[chunk["doc"]] = per_doc.get(chunk["doc"], 0) + 1
        used_tokens += cost
    return picked, used_tokens


print("[1] 원본")
print(f"  청크 {len(CHUNKS)}개, 토큰 {sum(len(c['tokens']) for c in CHUNKS)}개")
unique = dedupe(CHUNKS)
print(f"  근접 중복 제거 후: {len(unique)}개, 토큰 {sum(len(c['tokens']) for c in unique)}개")
print("  남은 ID:", [c["id"] for c in unique])
print(f"  a1-a2 Jaccard: {jaccard(CHUNKS[0]['tokens'], CHUNKS[1]['tokens']):.2f}")
print(f"  b1-b2 Jaccard: {jaccard(CHUNKS[3]['tokens'], CHUNKS[4]['tokens']):.2f}")

for budget in (12, 20):
    picked, used = select(unique, budget)
    print(f"\n[2] 예산 {budget}토큰")
    print(f"  선택 {len(picked)}개, 사용 {used}토큰, 문서 {len({c['doc'] for c in picked})}개")
    print("  ", [(c["id"], c["doc"], len(c["tokens"])) for c in picked])

print("""
[읽을 것]
 - a1/a2 는 거의 같은 내용이다. 하나만 남겨도 정보 손실이 거의 없다.
 - 예산이 작을수록 상위 청크만 들어간다. 어떤 문서가 빠졌는지 확인해야 한다.
 - 문서당 2개 제한이 없으면 doc-A 가 예산을 독식할 수 있다.
 - 중복 제거 → 문서당 제한 → 예산 채우기 순서가 토큰 효율에 유리하다.
 - 실제 토큰 수는 토크나이저로 센다. 여기서는 단어 수로 근사했다.""")
