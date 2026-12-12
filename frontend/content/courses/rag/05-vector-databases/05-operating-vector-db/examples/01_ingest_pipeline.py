"""멱등 인덱싱 파이프라인 — 버전·해시·tombstone·압축.

같은 배치를 두 번 실행해도 중복이 생기지 않고,
늦게 도착한 옛 버전 이벤트는 무시된다.
"""

import hashlib


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def apply_events(index: dict, events: list[dict], dlq: list | None = None):
    """index: {doc_id: {version, hash, deleted}} 를 제자리 갱신."""
    applied = ignored = 0
    for event in events:
        doc_id = event.get("id")
        version = event.get("version")
        if not doc_id or not isinstance(version, int):
            if dlq is not None:
                dlq.append(event)
            continue
        current = index.get(doc_id)
        if current and version <= current["version"]:
            ignored += 1
            continue
        if event["op"] == "upsert":
            index[doc_id] = {"version": version, "hash": event["hash"], "deleted": False}
        elif event["op"] == "delete":
            index[doc_id] = {"version": version, "hash": current["hash"] if current else "", "deleted": True}
        applied += 1
    return {"applied": applied, "ignored": ignored}


def compact(index: dict) -> int:
    dead = [doc_id for doc_id, row in index.items() if row["deleted"]]
    for doc_id in dead:
        del index[doc_id]
    return len(dead)


batch = [
    {"op": "upsert", "id": "doc-101", "version": 1, "hash": content_hash("반품은 7일 이내")},
    {"op": "upsert", "id": "doc-102", "version": 1, "hash": content_hash("배송비 6,000원")},
    {"op": "upsert", "id": "doc-103", "version": 1, "hash": content_hash("교환은 14일 이내")},
]
index: dict = {}
dlq: list = []

print("[1] 첫 배치:", apply_events(index, batch, dlq), "문서 수:", len(index))
print("[2] 같은 배치 재실행:", apply_events(index, batch, dlq), "문서 수:", len(index))

update = [{"op": "upsert", "id": "doc-101", "version": 2, "hash": content_hash("반품은 30일 이내")}]
print("[3] 내용 변경(v2):", apply_events(index, update, dlq))
print("    doc-101 hash:", index["doc-101"]["hash"])

stale = [{"op": "upsert", "id": "doc-101", "version": 1, "hash": content_hash("옛 내용")}]
print("[4] 늦은 v1 이벤트:", apply_events(index, stale, dlq), "→ 현재 hash 유지:", index["doc-101"]["hash"])

delete = [{"op": "delete", "id": "doc-102", "version": 2}]
print("[5] 삭제(v2):", apply_events(index, delete, dlq), "→ tombstone:", index["doc-102"]["deleted"])

bad = [{"op": "upsert", "id": "doc-999"}, {"op": "upsert", "id": None, "version": 1, "hash": "x"}]
print("[6] 잘못된 이벤트:", apply_events(index, bad, dlq), "→ DLQ:", len(dlq))

tombstones = sum(1 for row in index.values() if row["deleted"])
print(f"\n[7] 압축 전: 문서 {len(index)}개, tombstone {tombstones}개")
removed = compact(index)
print(f"    압축 후: 문서 {len(index)}개, 제거 {removed}개")

print("""
[읽을 것]
 - 버전 비교가 없으면 늦게 도착한 v1 이벤트가 v2 를 덮어쓴다. 분산 큐에서는 순서를 보장하기 어렵다.
 - 같은 배치를 다시 실행해도 applied=0 이 되어야 한다. 이것이 멱등성이다.
 - 삭제는 즉시 지우지 않고 tombstone 으로 표시한 뒤 압축한다. 검색에서는 deleted 를 제외해야 한다.
 - DLQ 에 쌓인 이벤트는 원인별로 재처리한다. 조용히 건너뛰면 검색 누락을 추적할 수 없다.""")
