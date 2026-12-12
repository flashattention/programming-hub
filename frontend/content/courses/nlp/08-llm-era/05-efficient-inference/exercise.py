"""실습: KV 캐시·양자화·speculative decoding 계산 (TODO를 채우세요)

1. kv_cache_bytes(layers, kv_heads, head_dim, seq_len, batch=1, dtype_bytes=2) -> int
   - K와 V 각각, 레이어·KV 헤드·헤드 차원·시퀀스·배치·바이트를 모두 곱합니다.
2. quantize_symmetric(x, bits=8) -> tuple[np.ndarray, float]
   - qmax = 2^(bits-1)-1, scale = max|x| / qmax
   - q = round(x / scale) 를 [-qmax, qmax] 로 자른 int8 배열
   - 모든 값이 0이면 scale=1.0, q=0
3. dequantize_symmetric(q, scale) -> np.ndarray
   - q * scale 을 float32 로 반환
4. speculative_stats(rounds) -> dict
   - rounds: [(drafted, accepted), ...]
   - acceptance_rate = accepted / drafted (drafted=0 이면 0.0)
   - tokens_per_target_call = (accepted + 라운드 수) / 라운드 수
   - target_calls = 라운드 수
"""

import numpy as np


def kv_cache_bytes(layers, kv_heads, head_dim, seq_len, batch=1, dtype_bytes=2):
    # TODO: K와 V를 모두 포함해 계산하세요.
    return 0


def quantize_symmetric(x, bits=8):
    x = np.asarray(x, dtype=np.float32)
    # TODO: 대칭 양자화를 구현하세요.
    return np.zeros_like(x, dtype=np.int8), 1.0


def dequantize_symmetric(q, scale):
    # TODO: 역양자화하세요.
    return np.zeros_like(q, dtype=np.float32)


def speculative_stats(rounds):
    # TODO: 수락률과 대상 호출당 생성 토큰 수를 계산하세요.
    return {"acceptance_rate": 0.0, "tokens_per_target_call": 0.0, "target_calls": 0}


if __name__ == "__main__":
    print(kv_cache_bytes(32, 8, 128, 4096))
    q, s = quantize_symmetric([-1.0, 0.0, 0.5, 1.0])
    print(q, s, dequantize_symmetric(q, s))

# ------------------------------------------------------------------ 자가 채점
assert kv_cache_bytes(32, 8, 128, 4096) == 536_870_912, "kv_cache_bytes: 32*8*128*4096*2*2 = 512 MiB"
assert kv_cache_bytes(1, 1, 2, 3, batch=2, dtype_bytes=4) == 2 * 1 * 1 * 2 * 3 * 2 * 4, "kv_cache_bytes: 모든 인자를 곱하세요"
assert kv_cache_bytes(12, 4, 64, 1024, batch=8) == 2 * 12 * 4 * 64 * 1024 * 8 * 2, "kv_cache_bytes: 배치를 포함하세요"

_q, _s = quantize_symmetric([-1.0, 0.0, 0.5, 1.0])
assert _q.dtype == np.int8, "quantize_symmetric: int8 배열"
assert _q.shape == (4,), "quantize_symmetric: 입력 모양 유지"
assert abs(_s - 1.0 / 127) < 1e-9, "quantize_symmetric: scale = max|x| / 127"
assert _q[3] == 127 and _q[0] == -127, "quantize_symmetric: 최대 절대값은 ±127"
_recon = dequantize_symmetric(_q, _s)
assert np.allclose(_recon, [-1.0, 0.0, 0.5, 1.0], atol=_s / 2 + 1e-9), "dequantize_symmetric: 반올림 오차 범위 안에서 복원해야 합니다"
assert dequantize_symmetric(np.array([0, 127], dtype=np.int8), 0.5).dtype == np.float32, "dequantize_symmetric: float32"

_zq, _zs = quantize_symmetric([0.0, 0.0])
assert _zs == 1.0 and np.all(_zq == 0), "quantize_symmetric: 0 벡터는 scale=1.0, q=0"
_rng = np.random.default_rng(0)
_x = _rng.normal(size=100)
_q2, _s2 = quantize_symmetric(_x)
assert np.max(np.abs(dequantize_symmetric(_q2, _s2) - _x)) <= _s2 / 2 + 1e-6, "quantize_symmetric: 반올림 오차는 scale/2 이내"

_stats = speculative_stats([(4, 3), (4, 1), (4, 0)])
assert _stats["target_calls"] == 3, "speculative_stats: 대상 호출 수"
assert abs(_stats["acceptance_rate"] - 4 / 12) < 1e-9, "speculative_stats: 수락률 = accepted/drafted"
assert abs(_stats["tokens_per_target_call"] - (4 + 3) / 3) < 1e-9, "speculative_stats: (accepted + 라운드 수)/라운드 수"
assert speculative_stats([])["tokens_per_target_call"] == 0.0, "speculative_stats: 빈 입력은 0.0"

print("✅ 모든 테스트 통과!")
