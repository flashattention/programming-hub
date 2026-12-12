"""벡터 저장량과 월 비용을 가정으로 추정한다.

숫자는 예시다. 실제 가격·압축률·오버헤드는 제품과 데이터에 따라 다르다.
중요한 것은 어느 항목이 비용을 지배하는지 보는 습관이다.
"""


def estimate(n, dim, *, links_per_node=32, replicas=1, overhead=0.30):
    """GB 단위의 메모리 추정. float32 = 4 bytes, 링크 ID = 4 bytes."""
    vector_gb = n * dim * 4 / 1e9
    links_gb = n * links_per_node * 4 / 1e9
    total = (vector_gb + links_gb) * (replicas + 1) * (1 + overhead)
    return vector_gb, links_gb, total


def monthly_cost(total_gb, usd_per_gb=0.20, base_usd=80):
    return base_usd + total_gb * usd_per_gb


print("[1] 규모별 메모리 추정 (384차원, M0=32, 복제 1, 오버헤드 30%)")
print(f"{'벡터 수':>12} {'원본GB':>10} {'링크GB':>10} {'총GB':>10} {'월USD':>10}")
for n in (100_000, 1_000_000, 5_000_000, 20_000_000):
    vec, links, total = estimate(n, 384)
    print(f"{n:>12,} {vec:>10.2f} {links:>10.2f} {total:>10.2f} {monthly_cost(total):>10.0f}")

print("\n[2] 차원과 복제의 영향 (100만 벡터)")
for dim in (384, 768, 1536):
    for replicas in (0, 2):
        vec, links, total = estimate(1_000_000, dim, replicas=replicas)
        print(f"  d={dim:<5} 복제={replicas} → 원본 {vec:5.2f}GB, 총 {total:6.2f}GB")

print("\n[3] 양자화했을 때 (100만, 1536차원, int8 = 1 byte 가정)")
vec, links, total = estimate(1_000_000, 1536, links_per_node=16)
quantized = vec / 4
print(f"  float32 총 {total:.2f}GB → int8 원본 {quantized:.2f}GB + 링크·오버헤드")
print(f"  대략 {(quantized + links) * 2 * 1.3:.2f}GB (복제 1, 오버헤드 30%)")

print("""
[4] 읽을 것
 - 384차원 100만 개의 원본은 1.54GB지만, 링크·복제·오버헤드를 더하면 4GB를 넘는다.
 - 차원을 4배로 늘리면 원본이 4배가 된다. 임베딩 모델 선택이 저장 비용을 바꾼다.
 - 복제는 가용성과 비용을 맞바꾼다. 복제 2개면 저장량이 3배가 된다.
 - 관리형은 저장량 외에 요청 수·컴퓨팅 시간으로도 과금할 수 있다. 위 계산은 하한선이다.
 - 가격표와 압축률은 바뀐다. 의사결정 시점의 실제 견적과 우리 데이터 표본으로 다시 계산한다.""")
