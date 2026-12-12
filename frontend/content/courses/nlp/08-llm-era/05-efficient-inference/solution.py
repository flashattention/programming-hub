"""실습: KV 캐시·양자화·speculative decoding 계산

1. kv_cache_bytes(...)
2. quantize_symmetric(x, bits=8)
3. dequantize_symmetric(q, scale)
4. speculative_stats(rounds)
"""

import numpy as np


def kv_cache_bytes(layers, kv_heads, head_dim, seq_len, batch=1, dtype_bytes=2):
    return 2 * layers * kv_heads * head_dim * seq_len * batch * dtype_bytes


def quantize_symmetric(x, bits=8):
    x = np.asarray(x, dtype=np.float32)
    qmax = 2 ** (bits - 1) - 1
    max_abs = float(np.max(np.abs(x))) if x.size else 0.0
    scale = max_abs / qmax if max_abs > 0 else 1.0
    q = np.clip(np.round(x / scale), -qmax, qmax).astype(np.int8)
    return q, float(scale)


def dequantize_symmetric(q, scale):
    return np.asarray(q, dtype=np.float32) * float(scale)


def speculative_stats(rounds):
    drafted = sum(d for d, _ in rounds)
    accepted = sum(a for _, a in rounds)
    calls = len(rounds)
    return {
        "acceptance_rate": accepted / drafted if drafted else 0.0,
        "tokens_per_target_call": (accepted + calls) / calls if calls else 0.0,
        "target_calls": calls,
    }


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
