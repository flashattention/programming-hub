"""데이터 규모와 메모리 예산으로 FAISS 인덱스 팩토리 후보를 좁힌다.

이 코드는 정답을 고르지 않는다. 벤치마크할 후보와 예상 메모리를 보여 준다.
실제 선택은 같은 데이터에서 recall@k와 p95 지연을 재서 결정한다.
"""


def estimate_gb(n, dim, *, bytes_per_vector=None, links_per_node=0, replicas=1, overhead=0.3):
    """대략적인 메모리 추정(GB). float32 원본은 dim*4 바이트."""
    vec_bytes = bytes_per_vector if bytes_per_vector is not None else dim * 4
    raw = n * (vec_bytes + links_per_node * 4) / 1e9
    return raw * replicas * (1 + overhead)


def suggest_factory(n, dim, recall_target, memory_budget_gb, *, replicas=1):
    """휴리스틱 후보 목록. 반환값은 (팩토리, 예상GB, 이유) 튜플의 리스트."""
    candidates = []

    flat_gb = estimate_gb(n, dim, replicas=replicas)
    candidates.append(("Flat", flat_gb, "정확 검색 기준선"))

    hnsw_gb = estimate_gb(n, dim, links_per_node=32, replicas=replicas)
    if hnsw_gb <= memory_budget_gb:
        candidates.append(("HNSW32", hnsw_gb, "높은 recall, 낮은 지연"))
    else:
        candidates.append(("HNSW32", hnsw_gb, "메모리 초과 — 후보에서 제외 검토"))

    ivf_gb = estimate_gb(n, dim, replicas=replicas)
    candidates.append(("IVF4096,Flat", ivf_gb, "대규모에서 nprobe로 속도 조절"))

    pq_gb = estimate_gb(n, dim, bytes_per_vector=48, replicas=replicas)
    if recall_target < 0.95:
        candidates.append(("IVF4096,PQ48", pq_gb, "메모리 절약, recall 손실 감수"))
    else:
        candidates.append(("IVF4096,PQ48", pq_gb, "recall 0.95+에는 리스코어링 필요"))

    return candidates


scenarios = [
    ("프로토타입", 50_000, 384, 0.95, 8.0),
    ("사내 문서", 1_000_000, 384, 0.95, 16.0),
    ("대규모 로그", 20_000_000, 384, 0.90, 32.0),
    ("고차원 실험", 5_000_000, 1536, 0.95, 32.0),
]

for name, n, dim, recall, budget in scenarios:
    print(f"\n[{name}] n={n:,} d={dim} recall목표={recall} 예산={budget}GB")
    for factory, gb, reason in suggest_factory(n, dim, recall, budget):
        flag = "OK " if gb <= budget else "초과"
        print(f"  {flag} {factory:<18} {gb:6.2f}GB  {reason}")

print("""
[읽을 것]
 - Flat은 항상 기준선으로 만든다. recall을 재려면 정확한 결과가 필요하다.
 - HNSW32는 링크 메모리가 추가된다. 예산을 넘으면 IVF+PQ나 DiskANN을 검토한다.
 - IVF+PQ는 48바이트/벡터로 원본을 크게 줄이지만, recall 손실과 리스코어링 비용이 있다.
 - 위 휴리스틱은 출발점이다. 실제 팩토리 문자열과 메모리는 FAISS 버전·구현에 따라 다르다.
 - 최종 결정은 같은 데이터에서 recall@10, p95 지연, 인덱스 크기를 함께 측정해 내린다.""")
