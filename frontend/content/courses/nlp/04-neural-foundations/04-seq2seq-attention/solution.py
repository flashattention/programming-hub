"""실습: Bahdanau 어텐션 직접 구현하기

1. bahdanau_score(s_prev, H, Wa, Ua, v) -> (T,)
   - H: (T,H) 인코더 상태, s_prev: (H,)
   - e_i = v · tanh(h_i Wa + s_prev Ua)
2. attention_weights(scores, mask=None) -> (T,)
   - 수치 안정적인 소프트맥스. mask 가 주어지면 False 위치의 가중치를 0으로.
   - mask 는 bool 배열(True=유효) 또는 0/1 배열.
3. context_vector(weights, H) -> (H,)
   - Σ_i weights_i · h_i
4. decoder_step(prev_emb, s_prev, H, params)
   -> (s_new, context, weights, logits)
   - prev_emb: (EMB,) 이전 출력 토큰의 임베딩
   - params = (Wy, Ws, Wc, b, Wa, Ua, v, Wo, bo)
     Wy(EMB,H), Ws(H,H), Wc(H,H), b(H,), Wa(H,H), Ua(H,H), v(H,),
     Wo(H,C), bo(C,)
   - e = score → a = softmax → c = a H
   - s_new = tanh(prev_emb Wy + s_prev Ws + c Wc + b)
   - logits = s_new Wo + bo
"""

import numpy as np


def bahdanau_score(s_prev, H, Wa, Ua, v):
    s_prev = np.asarray(s_prev, dtype=float)
    H = np.asarray(H, dtype=float)
    return np.tanh(H @ Wa + s_prev @ Ua) @ v


def attention_weights(scores, mask=None):
    scores = np.asarray(scores, dtype=float)
    if mask is not None:
        mask = np.asarray(mask).astype(bool)
        scores = np.where(mask, scores, -np.inf)
    scores = scores - np.max(scores)
    e = np.exp(scores)
    return e / e.sum()


def context_vector(weights, H):
    weights = np.asarray(weights, dtype=float)
    H = np.asarray(H, dtype=float)
    return weights @ H


def decoder_step(prev_emb, s_prev, H, params):
    Wy, Ws, Wc, b, Wa, Ua, v, Wo, bo = params
    H = np.asarray(H, dtype=float)
    e = bahdanau_score(s_prev, H, Wa, Ua, v)
    a = attention_weights(e)
    c = context_vector(a, H)
    s_new = np.tanh(prev_emb @ Wy + s_prev @ Ws + c @ Wc + b)
    logits = s_new @ Wo + bo
    return s_new, c, a, logits


if __name__ == "__main__":
    T, Hd = 4, 3
    H = np.eye(T)[:, :Hd]
    Wa, Ua, v = np.eye(Hd), np.eye(Hd), np.ones(Hd)
    s = H[3]
    a = attention_weights(bahdanau_score(s, H, Wa, Ua, v))
    print("weights:", np.round(a, 3))
    print("context:", context_vector(a, H))

# ------------------------------------------------------------------ 자가 채점
_H = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
_Wa, _Ua, _v = np.eye(2), np.eye(2), np.ones(2)
_s = np.array([1.0, 0.0])
_scores = bahdanau_score(_s, _H, _Wa, _Ua, _v)
assert _scores.shape == (3,), "bahdanau_score: (T,) 점수"
_manual = np.tanh(_H @ _Wa + _s @ _Ua) @ _v
assert np.allclose(_scores, _manual), "bahdanau_score: v·tanh(HWa + sUa) 공식을 확인하세요"

_a = attention_weights(_scores)
assert _a.shape == (3,) and np.isclose(_a.sum(), 1.0), "attention_weights: 합이 1 인 확률"
assert np.all(_a > 0), "attention_weights: 마스크가 없으면 모든 위치에 양수"
assert np.isclose(attention_weights(np.array([1000.0, 0.0]))[0], 1.0), "attention_weights: 큰 점수에서 overflow 없이 1"
_m = attention_weights(np.array([1.0, 2.0, 3.0]), mask=np.array([True, True, False]))
assert _m[2] == 0.0 and np.isclose(_m.sum(), 1.0), "attention_weights: 마스크된 위치는 0, 나머지 합은 1"
_m2 = attention_weights(np.array([1.0, 2.0, 3.0]), mask=np.array([1, 1, 0]))
assert _m2[2] == 0.0 and np.isclose(_m2.sum(), 1.0), "attention_weights: 0/1 마스크도 지원하세요"

_c = context_vector(np.array([0.5, 0.5, 0.0]), _H)
assert np.allclose(_c, [0.5, 0.5]), "context_vector: 가중 평균"
assert np.allclose(context_vector(np.array([0.0, 0.0, 1.0]), _H), [1.0, 1.0]), "context_vector: 한 위치만 선택"

T2, Hd, EMB, C = 5, 4, 3, 6
_rng = np.random.default_rng(0)
_H2 = _rng.normal(size=(T2, Hd))
_params = (
    _rng.normal(0, 0.3, (EMB, Hd)), _rng.normal(0, 0.3, (Hd, Hd)),
    _rng.normal(0, 0.3, (Hd, Hd)), np.zeros(Hd),
    _rng.normal(0, 0.3, (Hd, Hd)), _rng.normal(0, 0.3, (Hd, Hd)), _rng.normal(size=Hd),
    _rng.normal(0, 0.3, (Hd, C)), np.zeros(C),
)
_s_new, _ctx, _w, _logits = decoder_step(_rng.normal(size=EMB), np.zeros(Hd), _H2, _params)
assert _s_new.shape == (Hd,) and _ctx.shape == (Hd,) and _w.shape == (T2,) and _logits.shape == (C,), "decoder_step: 출력 모양"
assert np.isclose(_w.sum(), 1.0), "decoder_step: 어텐션 가중치 합은 1"
assert np.allclose(_ctx, _w @ _H2), "decoder_step: 문맥 벡터는 가중 평균"
assert np.all(np.abs(_s_new) <= 1.0), "decoder_step: 새 상태는 tanh 로 -1~1"

# 역순 정렬: 위치 원-핫에서 반대 위치를 질의하면 정확히 그 위치를 봐야 한다.
_T = 6
_Ho = np.eye(_T)
_po = (np.eye(_T), np.eye(_T), np.eye(_T), np.zeros(_T),
       np.eye(_T), np.eye(_T), -8.0 * np.ones(_T), np.zeros((_T, 1)), np.zeros(1))
for _t in range(_T):
    _q = _Ho[_T - 1 - _t]
    _, _, _att, _ = decoder_step(np.zeros(_T), _q, _Ho, _po)
    assert int(np.argmax(_att)) == _T - 1 - _t, f"decoder_step: 출력 {_t} 는 입력 {_T - 1 - _t} 를 봐야 합니다. 현재 {np.round(_att, 2)}"
    assert _att[_T - 1 - _t] > 0.9, "decoder_step: 정렬 가중치가 충분히 집중되어야 합니다"

_s1 = decoder_step(np.ones(EMB), np.zeros(Hd), _H2, _params)
_s2 = decoder_step(np.ones(EMB), np.zeros(Hd), _H2, _params)
assert all(np.allclose(a, b) for a, b in zip(_s1, _s2)), "decoder_step: 같은 입력이면 같은 결과여야 합니다"
print("✅ 모든 테스트 통과!")
