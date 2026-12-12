"""테넌트별 저장·질의·재색인 비용 추정.

숫자는 가정이다. 실제 단가는 벤더·리전·계약에 따라 다르다.
"""

TENANTS = [
    {"id": "acme", "docs": 2_400_000, "qps": 45, "reindex_per_month": 4},
    {"id": "beta", "docs": 180_000, "qps": 12, "reindex_per_month": 2},
    {"id": "gamma", "docs": 900_000, "qps": 20, "reindex_per_month": 3},
    {"id": "delta", "docs": 15_000, "qps": 3, "reindex_per_month": 1},
]

DIM = 384
BYTES_PER_FLOAT = 4
REPLICAS = 2
OVERHEAD = 0.3


def storage_gb(docs):
    raw = docs * DIM * BYTES_PER_FLOAT / 1e9
    return raw * REPLICAS * (1 + OVERHEAD)


def monthly_cost(t):
    storage = storage_gb(t["docs"]) * 0.20
    queries = t["qps"] * 60 * 60 * 24 * 30
    query_cost = queries / 1_000_000 * 0.50
    # 전체 재색인 1회 = 문서 수 × 임베딩 단가(가정: 100만 건당 2달러)
    embedding = t["reindex_per_month"] * t["docs"] / 1_000_000 * 2.0
    return storage, query_cost, embedding


print(f"{'tenant':<10}{'docs':>10}{'storageGB':>11}{'저장$':>8}{'질의$':>8}{'임베딩$':>9}{'합계$':>8}")
total = [0.0, 0.0, 0.0]
for t in TENANTS:
    s, q, e = monthly_cost(t)
    total[0] += s
    total[1] += q
    total[2] += e
    print(f"{t['id']:<10}{t['docs']:>10,}{storage_gb(t['docs']):>11.2f}{s:>8.0f}{q:>8.0f}{e:>9.0f}{s + q + e:>8.0f}")

print(f"{'합계':<10}{'':>10}{'':>11}{total[0]:>8.0f}{total[1]:>8.0f}{total[2]:>9.0f}{sum(total):>8.0f}")

print("""
[읽을 것]
 - 저장 비용은 문서 수×차원×4바이트×복제×(1+오버헤드)로 추정한다. 384차원은 1건당 약 1.5KB다.
 - 질의 비용은 QPS×시간으로 계산한다. 대화형 트래픽이 많으면 저장보다 질의가 비싸질 수 있다.
 - 재색인 비용은 문서 수×임베딩 단가다. 전체 재색인을 자주 하면 임베딩 비용이 지배한다.
 - 내용 해시로 바뀐 문서만 재임베딩하면 이 비용을 크게 줄일 수 있다.
 - 관리형은 최소 인스턴스·스냅샷·개발 환경 비용을 더해야 한다. 위 표는 하한선이다.""")
