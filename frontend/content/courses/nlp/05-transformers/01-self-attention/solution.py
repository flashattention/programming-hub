"""실습: 셀프 어텐션 직접 구현하기

구현할 함수
1. softmax(x, axis=-1)
   - 최댓값을 빼서 수치 안정성을 확보한 뒤 exp / sum.
2. scaled_dot_product_attention(Q, K, V, mask=None) -> (output, weights)
   - Q: (B, Tq, d_k), K: (B, Tk, d_k), V: (B, Tk, d_v)
   - scores = Q @ K^T / sqrt(d_k), mask 가 False 인 위치는 -1e9 로.
   - weights: (B, Tq, Tk), output: (B, Tq, d_v).
   - mask 는 (Tq, Tk), (B, 1, Tq, Tk), (B, 1, 1, Tk) 등 브로드캐스트 가능한 bool.
3. causal_mask(n) -> (n, n) bool
   - True = 볼 수 있음. 아래삼각행렬.
4. split_heads(X, n_heads) -> (B, h, T, d)
5. merge_heads(X) -> (B, T, h*d)
6. multi_head_attention(X, Wq, Wk, Wv, Wo, n_heads, mask=None) -> (output, weights)
   - X: (B, T, D). Wq/Wk/Wv/Wo: (D, D). weights: (B, h, T, T).
   - 헤드별 어텐션을 수행한 뒤 결합하고 Wo 를 곱합니다.
"""

import numpy as np


def softmax(x, axis=-1):
    x = np.asarray(x, dtype=float)
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)


def scaled_dot_product_attention(Q, K, V, mask=None):
    d_k = Q.shape[-1]
    scores = Q @ K.transpose(0, 2, 1) / np.sqrt(d_k)
    if mask is not None:
        shape = scores.shape
        scores = np.where(mask, scores, -1e9).reshape(shape)
    weights = softmax(scores, axis=-1)
    return weights @ V, weights


def causal_mask(n):
    return np.tril(np.ones((n, n), dtype=bool))


def split_heads(X, n_heads):
    B, T, D = X.shape
    d = D // n_heads
    return X.reshape(B, T, n_heads, d).transpose(0, 2, 1, 3)


def merge_heads(X):
    B, h, T, d = X.shape
    return X.transpose(0, 2, 1, 3).reshape(B, T, h * d)


def multi_head_attention(X, Wq, Wk, Wv, Wo, n_heads, mask=None):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv

    def heads(A):
        B, T, D = A.shape
        d = D // n_heads
        return A.reshape(B, T, n_heads, d).transpose(0, 2, 1, 3)

    q, k, v = heads(Q), heads(K), heads(V)
    d_k = q.shape[-1]
    scores = q @ k.transpose(0, 1, 3, 2) / np.sqrt(d_k)
    if mask is not None:
        shape = scores.shape
        scores = np.where(mask, scores, -1e9).reshape(shape)
    weights = softmax(scores, axis=-1)
    out = weights @ v
    merged = out.transpose(0, 2, 1, 3).reshape(X.shape[0], X.shape[1], -1)
    return merged @ Wo, weights


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    X = rng.normal(size=(1, 4, 8))
    W = rng.normal(size=(8, 8)) * 0.2
    out, w = multi_head_attention(X, W, W, W, W, 2, causal_mask(4))
    print("출력 모양:", out.shape)
    print("가중치 모양:", w.shape)
    print("첫 헤드 가중치:\n", np.round(w[0, 0], 3))

# ------------------------------------------------------------------ 자가 채점
_s = softmax(np.array([[1.0, 2.0, 3.0], [1000.0, 1000.0, 1000.0]]))
assert _s.shape == (2, 3), "softmax: 입력과 같은 모양을 반환하세요"
assert np.allclose(_s.sum(axis=-1), 1.0), "softmax: 각 행의 합이 1이어야 합니다"
assert np.all(np.isfinite(_s)), "softmax: 큰 값에서도 유한해야 합니다(최댓값 빼기)"
assert np.allclose(softmax(np.array([1.0, 2.0, 3.0]) + 10), softmax(np.array([1.0, 2.0, 3.0]))), \
    "softmax: 모든 값에 같은 상수를 더해도 결과가 같아야 합니다"
assert np.allclose(softmax(np.array([[0.0, 0.0], [1.0, 1.0]]), axis=0).sum(axis=0), 1.0), \
    "softmax: axis 인자를 지원해야 합니다"

_rng = np.random.default_rng(42)
_Q = _rng.normal(size=(2, 3, 4))
_K = _rng.normal(size=(2, 5, 4))
_V = _rng.normal(size=(2, 5, 6))
_out, _w = scaled_dot_product_attention(_Q, _K, _V)
assert _out.shape == (2, 3, 6), f"attention: 출력은 (B, Tq, d_v) 입니다. 현재 {_out.shape}"
assert _w.shape == (2, 3, 5), f"attention: 가중치는 (B, Tq, Tk) 입니다. 현재 {_w.shape}"
assert np.allclose(_w.sum(axis=-1), 1.0), "attention: 각 질의의 가중치 합이 1이어야 합니다"
_manual = softmax(_Q @ _K.transpose(0, 2, 1) / np.sqrt(4)) @ _V
assert np.allclose(_out, _manual, atol=1e-8), "attention: sqrt(d_k) 스케일과 V 가중 합을 확인하세요"

_cm = causal_mask(5)
assert _cm.shape == (5, 5) and _cm.dtype == bool, "causal_mask: (n, n) bool 행렬이어야 합니다"
assert _cm[4, 0] and not _cm[0, 4], "causal_mask: 아래삼각은 True, 위삼각은 False 입니다"
assert int(_cm.sum()) == 15, "causal_mask: True 의 개수는 n(n+1)/2 입니다"

_T = 5
_Qs = _rng.normal(size=(1, _T, 8))
_Ks = _rng.normal(size=(1, _T, 8))
_Vs = _rng.normal(size=(1, _T, 8))
_oc, _wc = scaled_dot_product_attention(_Qs, _Ks, _Vs, _cm)
assert np.allclose(_wc[0][np.triu(np.ones((_T, _T)), 1) == 1], 0.0), \
    "attention: 인과 마스크가 걸리면 미래 위치의 가중치는 0이어야 합니다"
_V2 = _Vs.copy()
_V2[:, -1] += 100.0
_oc2, _ = scaled_dot_product_attention(_Qs, _Ks, _V2, _cm)
assert np.allclose(_oc[:, :-1], _oc2[:, :-1]), "attention: 미래 토큰을 바꿔도 과거 출력은 변하지 않아야 합니다"

_pm = np.ones((1, 1, 1, _T), dtype=bool)
_pm[..., -1] = False
_op, _wp = scaled_dot_product_attention(_Qs, _Ks, _Vs, _pm)
assert np.allclose(_wp[..., -1], 0.0), "attention: 패딩 키의 가중치는 0이어야 합니다"
assert np.allclose(_op, scaled_dot_product_attention(_Qs, _Ks[:, :-1], _Vs[:, :-1], _pm[..., :-1])[0]), \
    "attention: 패딩 토큰은 출력에 영향을 주지 않아야 합니다"

_X = _rng.normal(size=(2, 4, 8))
_h = split_heads(_X, 4)
assert _h.shape == (2, 4, 4, 2), f"split_heads: (B, h, T, D//h) 여야 합니다. 현재 {_h.shape}"
assert np.allclose(_h[0, 2, 1], _X[0, 1, 4:6]), "split_heads: 헤드 축 순서를 확인하세요"
assert np.allclose(merge_heads(_h), _X), "merge_heads: split_heads 의 역변환이어야 합니다"

_W = _rng.normal(size=(8, 8)) * 0.2
_mo, _mw = multi_head_attention(_X, _W, _W, _W, _W, 4, causal_mask(4))
assert _mo.shape == (2, 4, 8), f"multi_head: 출력은 (B, T, D) 입니다. 현재 {_mo.shape}"
assert _mw.shape == (2, 4, 4, 4), f"multi_head: 가중치는 (B, h, T, T) 입니다. 현재 {_mw.shape}"
assert np.allclose(_mw.sum(axis=-1), 1.0), "multi_head: 헤드별 가중치 합이 1이어야 합니다"
assert np.allclose(_mw[..., np.triu(np.ones((4, 4)), 1) == 1], 0.0), \
    "multi_head: 인과 마스크를 헤드별 점수에 적용해야 합니다"

_expected_heads = []
for _i in range(4):
    _q, _k, _v = _X @ _W, _X @ _W, _X @ _W
    _qh = split_heads(_q, 4)[:, _i]
    _kh = split_heads(_k, 4)[:, _i]
    _vh = split_heads(_v, 4)[:, _i]
    _oh, _ = scaled_dot_product_attention(_qh, _kh, _vh, causal_mask(4))
    _expected_heads.append(_oh)
_expected = merge_heads(np.stack(_expected_heads, axis=1)) @ _W
assert np.allclose(_mo, _expected, atol=1e-8), "multi_head: 헤드 결합 후 Wo 를 곱해야 합니다"

assert np.allclose(multi_head_attention(_X, _W, _W, _W, _W, 1, causal_mask(4))[0],
                   scaled_dot_product_attention(_X @ _W, _X @ _W, _X @ _W, causal_mask(4))[0] @ _W), \
    "multi_head: 헤드가 1개면 일반 어텐션과 같아야 합니다"

print("✅ 모든 테스트 통과!")
