"""권한 필터를 검색 전에 적용하는 것과 후에 적용하는 것의 차이를 본다."""

DOCS = [
    {"id": "b1", "tenant": "B", "roles": ["support"], "clearance": 1, "text": "B사 반품 정책"},
    {"id": "b2", "tenant": "B", "roles": ["support"], "clearance": 1, "text": "B사 배송 정책"},
    {"id": "b3", "tenant": "B", "roles": ["support"], "clearance": 2, "text": "B사 내부 메모"},
    {"id": "a1", "tenant": "A", "roles": ["support"], "clearance": 1, "text": "A사 반품 정책"},
    {"id": "a2", "tenant": "A", "roles": ["admin"], "clearance": 3, "text": "A사 인사 정보"},
    {"id": "p1", "tenant": "public", "roles": [], "clearance": 1, "text": "공통 FAQ"},
]

USER_A = {"id": "u1", "tenant": "A", "roles": ["support"], "clearance": 1}

# 검색기는 이미 관련도 순으로 정렬되어 있다고 가정한다.
RANKED = ["b1", "b2", "b3", "a1", "a2", "p1"]


def allowed(doc, user):
    if doc["tenant"] not in (user["tenant"], "public"):
        return False
    if doc["clearance"] > user["clearance"]:
        return False
    return bool(set(doc["roles"]) & set(user["roles"])) or not doc["roles"]


print("[1] 사용자 A 의 권한")
print(" ", USER_A)

print("\n[2] 사후 필터 — 상위 3개를 먼저 뽑고 권한으로 거른다")
top3 = [next(d for d in DOCS if d["id"] == doc_id) for doc_id in RANKED[:3]]
post = [doc for doc in top3 if allowed(doc, USER_A)]
print("  상위 3:", [doc["id"] for doc in top3])
print("  남은 결과:", [doc["id"] for doc in post])

print("\n[3] 사전 필터 — 권한을 먼저 적용하고 상위 3개를 뽑는다")
pre = [doc for doc in DOCS if allowed(doc, USER_A)]
pre.sort(key=lambda doc: RANKED.index(doc["id"]))
print("  허용 문서:", [doc["id"] for doc in pre])
print("  상위 3:", [doc["id"] for doc in pre[:3]])

print("\n[4] 비교")
print("  사후 필터는 권한 없는 문서가 상위를 차지하면 결과가 비거나 부족해진다.")
print("  사전 필터는 볼 수 있는 문서 중에서 순위를 매기므로 컨텍스트가 채워진다.")
print("  두 방식을 함께 쓰면 필터 버그와 캐시 오염을 이중으로 막을 수 있다.")

print("\n[5] 캐시 키에 권한을 넣지 않았을 때")
bad_key = "반품 정책"
print(f"  잘못된 키: {bad_key!r} — B사 사용자와 A사 사용자가 같은 답변을 받을 수 있다.")
good_key = (USER_A["tenant"], tuple(USER_A["roles"]), USER_A["clearance"], "index:v7", "반품 정책")
print(f"  올바른 키: {good_key}")
