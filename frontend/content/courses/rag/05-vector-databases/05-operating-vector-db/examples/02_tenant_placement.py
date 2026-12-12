"""테넌트 배치 전략 — 공유 컬렉션, 테넌트별 컬렉션, 샤드.

문서 수와 격리 요구로 전략을 고르고, 공유 샤드의 부하를 확인한다.
"""

import hashlib

TENANTS = [
    {"id": "acme", "docs": 2_400_000, "isolation": True, "qps": 45},
    {"id": "beta", "docs": 180_000, "isolation": False, "qps": 12},
    {"id": "gamma", "docs": 900_000, "isolation": True, "qps": 20},
    {"id": "delta", "docs": 15_000, "isolation": False, "qps": 3},
    {"id": "epsilon", "docs": 40_000, "isolation": False, "qps": 5},
    {"id": "zeta", "docs": 3_000_000, "isolation": True, "qps": 60},
]

SHARDS = ["shard-0", "shard-1", "shard-2", "shard-3"]


def choose_strategy(tenant):
    if tenant["docs"] >= 2_000_000:
        return "dedicated"
    if tenant["isolation"]:
        return "collection"
    return "shared"


def shard_for(tenant_id):
    digest = hashlib.sha256(tenant_id.encode()).digest()
    return SHARDS[int.from_bytes(digest[:4], "big") % len(SHARDS)]


load = {s: {"docs": 0, "qps": 0, "tenants": []} for s in SHARDS}
print(f"{'tenant':<10}{'docs':>10}{'qps':>6}  {'strategy':<12}{'placement'}")
print("-" * 52)
for t in TENANTS:
    strategy = choose_strategy(t)
    if strategy == "dedicated":
        placement = f"전용 컬렉션/샤드 ({t['id']})"
    elif strategy == "collection":
        placement = f"테넌트 컬렉션 ({t['id']})"
    else:
        shard = shard_for(t["id"])
        placement = shard
        load[shard]["docs"] += t["docs"]
        load[shard]["qps"] += t["qps"]
        load[shard]["tenants"].append(t["id"])
    print(f"{t['id']:<10}{t['docs']:>10,}{t['qps']:>6}  {strategy:<12}{placement}")

print("\n[공유 샤드 부하]")
for shard, row in load.items():
    flag = "  ← 핫 샤드 후보" if row["docs"] > 2_500_000 or row["qps"] > 50 else ""
    print(f"  {shard}: docs={row['docs']:,} qps={row['qps']} tenants={row['tenants']}{flag}")

print("""
[읽을 것]
 - 200만 문서 이상이거나 격리 요구가 강한 테넌트는 전용 배치를 검토한다.
 - 소규모 테넌트는 공유 컬렉션/샤드에 묶어 운영 객체 수를 줄인다.
 - 해시 배치는 균등하지만, 한 테넌트가 핫 샤드를 만들 수 있다. 부하를 함께 본다.
 - 테넌트 분포가 바뀌면 리밸런싱이 필요하다. 처음 배치를 영구적으로 가정하지 않는다.
 - 격리 요구는 보안·계약·규제에서 나온다. 비용보다 먼저 확인해야 하는 경우가 많다.""")
