"""KV 캐시 메모리 계산과 긴 문맥의 비용.

자기회귀 생성은 이전 토큰의 Key/Value를 캐시합니다.
캐시 크기는 레이어·KV 헤드·헤드 차원·시퀀스 길이·배치에 비례합니다.
"""


def mib(n):
    return n / (1024 ** 2)


def kv_cache_bytes(layers, kv_heads, head_dim, seq_len, batch=1, dtype_bytes=2):
    # K와 V 각각, 레이어마다, 배치·시퀀스·헤드·차원
    return 2 * layers * kv_heads * head_dim * seq_len * batch * dtype_bytes


configs = [
    ("7B급 (32층, KV 32헤드, d=128)", dict(layers=32, kv_heads=32, head_dim=128)),
    ("7B급 GQA (32층, KV 8헤드, d=128)", dict(layers=32, kv_heads=8, head_dim=128)),
    ("70B급 (80층, KV 8헤드, d=128)", dict(layers=80, kv_heads=8, head_dim=128)),
]

print("=== KV 캐시 크기 (배치 1, fp16, 4k 문맥) ===")
for name, cfg in configs:
    size = kv_cache_bytes(seq_len=4096, batch=1, **cfg)
    print(f"{name:<38} {mib(size):8.1f} MiB")

print()
print("=== 문맥 길이에 따른 증가 (7B GQA) ===")
cfg = dict(layers=32, kv_heads=8, head_dim=128)
for seq in (1024, 4096, 16384, 65536):
    size = kv_cache_bytes(seq_len=seq, batch=1, **cfg)
    print(f"seq={seq:>6}  cache={mib(size):8.1f} MiB")

print()
print("=== 배치가 늘면 선형 증가 ===")
for batch in (1, 8, 32):
    size = kv_cache_bytes(seq_len=4096, batch=batch, **cfg)
    print(f"batch={batch:>2}  cache={mib(size):8.1f} MiB")

print()
print("=== 캐시 vs 재계산 ===")
# 캐시 없이 매 토큰마다 전체 시퀀스의 K/V를 다시 계산한다고 가정한 비교(개념적)
seq = 4096
cached = kv_cache_bytes(seq_len=seq, batch=1, **cfg)
print("캐시 크기:", f"{mib(cached):.1f} MiB")
print("재계산은 토큰마다 1..T 위치의 K/V를 다시 만들어 계산량이 O(T^2)로 늘어납니다.")
print("캐시는 메모리를 쓰는 대신 디코딩 단계의 중복 계산을 없앱니다.")

print()
print("실무 포인트:")
print("- GQA/MQA는 KV 헤드를 줄여 캐시를 크게 절감합니다.")
print("- 긴 문맥·큰 배치에서는 캐시가 GPU 메모리를 지배합니다.")
print("- PagedAttention·prefix caching으로 단편화와 중복을 줄입니다.")
print("- 이 계산은 모델 구조와 dtype에 따라 달라지므로 실제 설정으로 측정합니다.")
