"""실습: 컨텍스트 구성 — 정답"""


def jaccard(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def dedupe(chunks: list[dict], threshold: float = 0.8) -> list[dict]:
    kept = []
    for chunk in chunks:
        if all(jaccard(chunk["tokens"], other["tokens"]) < threshold for other in kept):
            kept.append(chunk)
    return kept


def select_with_budget(chunks: list[dict], budget: int, max_per_doc: int = 2) -> list[dict]:
    per_doc: dict[str, int] = {}
    selected, used = [], 0
    for chunk in chunks:
        if per_doc.get(chunk["doc"], 0) >= max_per_doc:
            continue
        cost = len(chunk["tokens"])
        if used + cost > budget:
            continue
        selected.append(chunk)
        per_doc[chunk["doc"]] = per_doc.get(chunk["doc"], 0) + 1
        used += cost
    return selected


def arrange_edges(chunks: list[dict]) -> list[dict]:
    if len(chunks) <= 2:
        return list(chunks)
    return [chunks[0]] + list(chunks[2:]) + [chunks[1]]


def format_context(chunks: list[dict]):
    text_parts, mapping = [], {}
    for number, chunk in enumerate(chunks, start=1):
        mapping[number] = chunk["id"]
        text_parts.append(f"[{number}] source={chunk['id']} title={chunk['title']}\n{chunk['text']}")
    return "\n\n".join(text_parts), mapping


if __name__ == "__main__":
    chunks = [
        {"id": "a1", "doc": "A", "title": "반품", "text": "반품 7일", "tokens": ["반품", "7일"]},
        {"id": "a2", "doc": "A", "title": "반품", "text": "반품 7일 가능", "tokens": ["반품", "7일", "가능"]},
    ]
    print(jaccard(chunks[0]["tokens"], chunks[1]["tokens"]))
    print(dedupe(chunks))
    print(arrange_edges(chunks))
    print(format_context(chunks))

    # ------------------------------------------------------------------ 자가 채점
    assert jaccard(["a", "b"], ["a", "b"]) == 1.0, "같은 집합"
    assert jaccard(["a"], ["b"]) == 0.0, "겹침 없음"
    assert jaccard([], []) == 0.0, "빈 입력"

    chunks = [
        {"id": "a1", "doc": "A", "title": "반품", "text": "반품 7일", "tokens": ["반품", "7일", "이내", "신청"]},
        {"id": "a2", "doc": "A", "title": "반품", "text": "반품 7일 가능", "tokens": ["반품", "7일", "이내", "신청", "가능"]},
        {"id": "a3", "doc": "A", "title": "반품", "text": "배송비", "tokens": ["반품", "배송비", "6000원", "왕복"]},
        {"id": "b1", "doc": "B", "title": "환불", "text": "환불 3일", "tokens": ["환불", "검수", "3일", "처리"]},
        {"id": "c1", "doc": "C", "title": "교환", "text": "교환 14일", "tokens": ["교환", "14일", "옵션"]},
    ]
    unique = dedupe(chunks)
    assert [c["id"] for c in unique] == ["a1", "a3", "b1", "c1"], [c["id"] for c in unique]
    assert [c["id"] for c in dedupe(chunks[:2], threshold=0.95)] == ["a1", "a2"], "임계값 조정"

    budgeted = select_with_budget(unique, budget=10, max_per_doc=2)
    assert [c["id"] for c in budgeted] == ["a1", "a3"], [c["id"] for c in budgeted]
    capped = select_with_budget(unique, budget=100, max_per_doc=1)
    assert [c["id"] for c in capped] == ["a1", "b1", "c1"], [c["id"] for c in capped]
    assert len(select_with_budget(unique, budget=0)) == 0, "예산 0"

    ordered = arrange_edges(unique)
    assert [c["id"] for c in ordered] == ["a1", "b1", "c1", "a3"], [c["id"] for c in ordered]
    assert [c["id"] for c in arrange_edges(unique[:2])] == ["a1", "a3"], "2개 이하는 그대로"

    text, mapping = format_context(ordered)
    assert "[1] source=a1 title=반품" in text, text
    assert text.count("source=") == 4, "모든 청크에 출처"
    assert mapping == {1: "a1", 2: "b1", 3: "c1", 4: "a3"}, mapping

    print("✅ 모든 테스트 통과!")
