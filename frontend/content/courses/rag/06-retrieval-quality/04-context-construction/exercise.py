"""실습: 컨텍스트 구성 — 중복 제거·예산·순서·인용

1. jaccard(a, b) -> float
   - 두 토큰 리스트의 집합 Jaccard. 둘 다 비어 있으면 0.0.

2. dedupe(chunks, threshold=0.8) -> list[dict]
   - chunks: [{"id", "doc", "tokens", ...}, ...]
   - 앞에서부터 보며, 이미 남긴 청크와 Jaccard >= threshold 이면 버린다.
   - 순서를 유지한다.

3. select_with_budget(chunks, budget, max_per_doc=2) -> list[dict]
   - 앞에서부터 보며:
     · 그 문서에서 이미 max_per_doc 개를 골랐으면 건너뛴다.
     · len(tokens) 를 더했을 때 budget 을 넘으면 건너뛴다.
     · 아니면 고르고 사용 토큰을 늘린다.

4. arrange_edges(chunks) -> list[dict]
   - 2개 이하면 그대로.
   - 3개 이상이면 첫 번째를 맨 앞, 두 번째를 맨 끝, 나머지는 중간 순서 유지.

5. format_context(chunks) -> (text, mapping)
   - 각 청크에 1부터 번호를 붙여
     "[1] source=<id> title=<title>\\n<text>" 형식으로 join.
   - mapping: {번호(int): id(str)}

힌트: set, dict, enumerate 를 사용합니다.
"""


def jaccard(a: list[str], b: list[str]) -> float:
    # TODO
    return 0.0


def dedupe(chunks: list[dict], threshold: float = 0.8) -> list[dict]:
    # TODO
    return list(chunks)


def select_with_budget(chunks: list[dict], budget: int, max_per_doc: int = 2) -> list[dict]:
    # TODO
    return []


def arrange_edges(chunks: list[dict]) -> list[dict]:
    # TODO
    return list(chunks)


def format_context(chunks: list[dict]):
    # TODO
    return "", {}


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
    assert jaccard(["a", "b"], ["a", "b"]) == 1.0, "같은 토큰 집합의 Jaccard는 1.0이어야 합니다"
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
