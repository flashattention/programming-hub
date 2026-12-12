"""실습: 멱등 인덱싱 파이프라인과 테넌트 배치

1. apply_events(index, events, dlq=None) -> {"applied": int, "ignored": int}
   - index: {doc_id: {"version": int, "hash": str, "deleted": bool}}
   - event: {"op": "upsert"|"delete", "id": str, "version": int, "hash": str}
   - 같은 id 의 현재 version 보다 이벤트 version 이 작거나 같으면 무시(ignored).
   - upsert 는 version/hash/deleted=False 로 덮어쓴다.
   - delete 는 deleted=True 로 표시하고 기존 hash 를 유지한다(없으면 "").
   - id 또는 version 이 잘못된 이벤트는 dlq 에 넣고 applied/ignored 에 세지 않는다.

2. compact(index) -> int
   - deleted=True 인 항목을 모두 제거하고 제거 개수를 반환한다.

3. choose_strategy(tenant) -> "dedicated" | "collection" | "shared"
   - tenant: {"id", "docs", "isolation"}
   - docs >= 2,000,000 → "dedicated"
   - isolation 이 True → "collection"
   - 그 밖 → "shared"

4. shard_for(tenant_id, shards) -> str
   - sha256(tenant_id) 앞 4바이트를 정수로 바꿔 shards 길이로 나눈 나머지.
   - 같은 입력은 항상 같은 샤드를 돌려준다.

힌트: hashlib.sha256(...).digest(), int.from_bytes(...) 를 사용합니다.
"""

import hashlib


def apply_events(index: dict, events: list[dict], dlq: list | None = None) -> dict:
    # TODO: 버전 비교, upsert/delete, 잘못된 이벤트 DLQ
    return {"applied": 0, "ignored": 0}


def compact(index: dict) -> int:
    # TODO: deleted 항목 제거
    return 0


def choose_strategy(tenant: dict) -> str:
    # TODO: 문서 수와 격리 요구로 전략 선택
    return "shared"


def shard_for(tenant_id: str, shards: list[str]) -> str:
    # TODO: 안정적인 해시로 샤드 선택
    return shards[0]


if __name__ == "__main__":
    idx = {}
    print(apply_events(idx, [{"op": "upsert", "id": "a", "version": 1, "hash": "h1"}]))
    print("전략:", choose_strategy({"id": "a", "docs": 10, "isolation": False}))
    print("샤드:", shard_for("acme", ["s0", "s1", "s2", "s3"]))

    # ------------------------------------------------------------------ 자가 채점
    index: dict = {}
    batch = [
        {"op": "upsert", "id": "a", "version": 1, "hash": "h1"},
        {"op": "upsert", "id": "b", "version": 1, "hash": "h2"},
    ]
    assert apply_events(index, batch) == {"applied": 2, "ignored": 0}, "첫 배치는 2건 적용"
    assert len(index) == 2 and index["a"]["hash"] == "h1", "상태 확인"

    assert apply_events(index, batch) == {"applied": 0, "ignored": 2}, "같은 배치는 멱등"
    assert len(index) == 2, "중복이 생기면 안 됩니다"

    stale = [{"op": "upsert", "id": "a", "version": 1, "hash": "old"}]
    assert apply_events(index, stale) == {"applied": 0, "ignored": 1}, "낮은 버전은 무시"
    assert index["a"]["hash"] == "h1", "옛 이벤트가 덮어쓰면 안 됩니다"

    newer = [{"op": "upsert", "id": "a", "version": 2, "hash": "h3"}]
    assert apply_events(index, newer) == {"applied": 1, "ignored": 0}, "높은 버전은 적용"
    assert index["a"] == {"version": 2, "hash": "h3", "deleted": False}, index["a"]

    delete = [{"op": "delete", "id": "b", "version": 2}]
    assert apply_events(index, delete) == {"applied": 1, "ignored": 0}, "삭제 이벤트 적용"
    assert index["b"]["deleted"] is True and index["b"]["hash"] == "h2", "삭제는 tombstone"
    assert apply_events(index, [{"op": "upsert", "id": "b", "version": 1, "hash": "h9"}]) == {"applied": 0, "ignored": 1}, "삭제 후 옛 버전 무시"

    dlq: list = []
    bad = [{"op": "upsert", "id": "c"}, {"op": "upsert", "id": None, "version": 1, "hash": "x"}]
    assert apply_events(index, bad, dlq) == {"applied": 0, "ignored": 0}, "잘못된 이벤트는 세지 않음"
    assert len(dlq) == 2, f"DLQ 에 2건: {dlq}"

    assert compact(index) == 1, "tombstone 1건 제거"
    assert "b" not in index and "a" in index, f"압축 후 상태: {index}"
    assert compact(index) == 0, "더 지울 것이 없으면 0"

    assert choose_strategy({"id": "x", "docs": 3_000_000, "isolation": False}) == "dedicated", "대규모"
    assert choose_strategy({"id": "x", "docs": 500_000, "isolation": True}) == "collection", "격리"
    assert choose_strategy({"id": "x", "docs": 500_000, "isolation": False}) == "shared", "소규모 공유"
    assert choose_strategy({"id": "x", "docs": 10_000, "isolation": True}) == "collection", "작아도 격리"

    shards = ["s0", "s1", "s2", "s3"]
    first = shard_for("acme", shards)
    assert first in shards, "샤드 목록 안의 값"
    assert shard_for("acme", shards) == first, "같은 테넌트는 같은 샤드"
    used = {shard_for(f"tenant-{i}", shards) for i in range(100)}
    assert len(used) >= 2, f"여러 샤드로 분산되어야 합니다: {used}"

    print("✅ 모든 테스트 통과!")
