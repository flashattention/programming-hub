"""실습: HMM 품사 태거와 비터비 알고리즘 직접 구현하기

tagged_corpus.txt(형태소/태그)로 HMM 을 학습하고, 비터비 알고리즘으로 새 문장의 품사를 붙입니다.
모든 확률은 자연로그 값으로 저장합니다.

1. HMM.fit(sents, alpha)
   - sents: [[(단어, 태그), ...], ...]
   - self.tags  = 정렬된 태그 목록,  self.vocab = 정렬된 단어 목록 + ["<unk>"] (맨 끝)
   - self.log_start[t]    = log P(t | 문장 시작)  = log( (시작 태그가 t 인 문장 수 + α) / (문장 수 + α·T) )
   - self.log_trans[a, b] = log P(b | a)          = log( (a 다음 b 가 온 횟수 + α) / (a 다음에 무언가 온 횟수 + α·T) )
   - self.log_emit[t, w]  = log P(w | t)          = log( (태그 t 로 나온 단어 w 의 횟수 + α) / (태그 t 의 토큰 수 + α·V) )
     T = 태그 수, V = len(self.vocab)  (<unk> 포함, <unk> 의 횟수는 0)
2. viterbi(obs, log_start, log_trans, log_emit)   ← HMM 과 독립된 함수
   - obs: 단어 번호 리스트. 반환: 로그 확률 합
       log_start[t1] + log_emit[t1, o1] + Σ_i ( log_trans[t_{i-1}, t_i] + log_emit[t_i, o_i] )
     이 가장 큰 태그 번호 리스트.
   - V[i, t] 와 역추적 표 back[i, t] 를 채운 뒤, 마지막 열의 최댓값에서 거꾸로 따라갑니다.
3. HMM.tag(words)
   - 모르는 단어는 "<unk>" 번호로 바꿔 viterbi 를 부르고, 태그 '이름' 리스트를 반환합니다.
"""

import itertools
from pathlib import Path

import numpy as np


class HMM:
    def fit(self, sents: list[list[tuple[str, str]]], alpha: float = 0.1) -> "HMM":
        self.tags = sorted({t for s in sents for _, t in s})
        self.vocab = sorted({w for s in sents for w, _ in s}) + ["<unk>"]
        ti = {t: i for i, t in enumerate(self.tags)}
        self.w2i = {w: j for j, w in enumerate(self.vocab)}
        T, V = len(self.tags), len(self.vocab)
        start, trans, emit = np.zeros(T), np.zeros((T, T)), np.zeros((T, V))
        for s in sents:
            tags = [ti[t] for _, t in s]
            start[tags[0]] += 1
            for a, b in zip(tags, tags[1:]):
                trans[a, b] += 1
            for (w, _), t in zip(s, tags):
                emit[t, self.w2i[w]] += 1
        self.log_start = np.log((start + alpha) / (start.sum() + alpha * T))
        self.log_trans = np.log((trans + alpha) / (trans.sum(axis=1, keepdims=True) + alpha * T))
        self.log_emit = np.log((emit + alpha) / (emit.sum(axis=1, keepdims=True) + alpha * V))
        return self

    def tag(self, words: list[str]) -> list[str]:
        obs = [self.w2i.get(w, self.w2i["<unk>"]) for w in words]
        return [self.tags[i] for i in viterbi(obs, self.log_start, self.log_trans, self.log_emit)]


def viterbi(obs: list[int], log_start: np.ndarray, log_trans: np.ndarray, log_emit: np.ndarray) -> list[int]:
    n, T = len(obs), len(log_start)
    V = np.full((n, T), -np.inf)
    back = np.zeros((n, T), dtype=int)
    V[0] = log_start + log_emit[:, obs[0]]
    for i in range(1, n):
        cand = V[i - 1][:, None] + log_trans  # cand[앞 태그, 지금 태그]
        back[i] = cand.argmax(axis=0)
        V[i] = cand.max(axis=0) + log_emit[:, obs[i]]
    path = [int(V[-1].argmax())]
    for i in range(n - 1, 0, -1):
        path.append(int(back[i, path[-1]]))
    return path[::-1]


def load_corpus() -> list[list[tuple[str, str]]]:
    lines = (Path(__file__).parent / "tagged_corpus.txt").read_text(encoding="utf-8").strip().split("\n")
    return [[tuple(tok.rsplit("/", 1)) for tok in line.split()] for line in lines]  # type: ignore[misc]


if __name__ == "__main__":
    hmm = HMM().fit(load_corpus())
    for s in ["가방 안 에 카드 가 있 어요", "주문 안 되 어요", "이 상자 안 에 영수증 이 없 어요"]:
        print(s, "→", hmm.tag(s.split()))

# ------------------------------------------------------------------ 자가 채점
_toy = [[("a", "X"), ("b", "Y")], [("a", "X"), ("a", "X")], [("b", "Y")]]
_h = HMM().fit(_toy, alpha=1.0)
assert _h.tags == ["X", "Y"] and _h.vocab == ["a", "b", "<unk>"], "fit: tags 는 정렬, vocab 은 정렬된 단어 + 맨 끝 '<unk>' 입니다"
assert np.allclose(np.exp(_h.log_start), [(2 + 1) / (3 + 2), (1 + 1) / (3 + 2)]), "fit: log_start = log((시작 태그 개수 + α)/(문장 수 + α·T))"
assert np.allclose(np.exp(_h.log_trans), [[(1 + 1) / (2 + 2), (1 + 1) / (2 + 2)], [1 / 2, 1 / 2]]), "fit: log_trans 는 '앞 태그' 기준으로 정규화합니다(행 = 앞 태그)"
assert np.allclose(np.exp(_h.log_emit[0]), [(3 + 1) / (3 + 3), 1 / 6, 1 / 6]), "fit: log_emit[t, w] = log((count + α)/(태그 t 토큰 수 + α·V)), V 는 <unk> 포함"

_corpus = load_corpus()
_hmm = HMM().fit(_corpus, alpha=0.1)
assert np.isclose(np.exp(_hmm.log_start).sum(), 1.0), "log_start 의 확률 합은 1 이어야 합니다"
assert np.allclose(np.exp(_hmm.log_trans).sum(axis=1), 1.0), "log_trans 의 각 행(앞 태그)의 확률 합은 1 이어야 합니다"
assert np.allclose(np.exp(_hmm.log_emit).sum(axis=1), 1.0), "log_emit 의 각 행(태그)의 확률 합은 1 이어야 합니다"
assert _hmm.log_emit.shape == (len(_hmm.tags), len(_hmm.vocab)), "log_emit 의 모양은 (태그 수, 어휘 수) 입니다"


def _brute(obs, ls, lt, le):
    best, arg = -np.inf, None
    for path in itertools.product(range(len(ls)), repeat=len(obs)):
        s = ls[path[0]] + le[path[0], obs[0]] + sum(lt[path[i - 1], path[i]] + le[path[i], obs[i]] for i in range(1, len(obs)))
        if s > best:
            best, arg = s, list(path)
    return arg


_rng = np.random.default_rng(7)
for _trial in range(30):
    _T, _V, _n = _rng.integers(2, 5), _rng.integers(2, 6), _rng.integers(1, 6)
    _ls = np.log(_rng.dirichlet(np.ones(_T)))
    _lt = np.log(_rng.dirichlet(np.ones(_T), size=_T))
    _le = np.log(_rng.dirichlet(np.ones(_V), size=_T))
    _obs = list(_rng.integers(0, _V, size=_n))
    assert viterbi(_obs, _ls, _lt, _le) == _brute(_obs, _ls, _lt, _le), "viterbi: 모든 태그 열을 전수 조사한 최선 경로와 달라요. 전이 행렬의 방향(행=앞 태그)과 역추적을 확인하세요"

_tests = [
    ("가방 안 에 카드 가 있 어요", "NOUN NOUN JOSA NOUN JOSA ADJ EOMI"),
    ("포인트 안 쌓이 어요", "NOUN ADV VERB EOMI"),
    ("이 상자 안 에 이 카드 가 있 어요", "DET NOUN NOUN JOSA DET NOUN JOSA ADJ EOMI"),
    ("가게 에 가 어서 환불 하 었 어요", "NOUN JOSA VERB EOMI NOUN VERB EOMI EOMI"),
    ("냉장고 안 이 비 어 있 어요", "NOUN NOUN JOSA VERB EOMI VERB EOMI"),
    ("이 쿠폰 이 안 보이 어요", "DET NOUN JOSA ADV VERB EOMI"),
]
for _s, _g in _tests:
    _pred = _hmm.tag(_s.split())
    assert _pred == _g.split(), f"tag: '{_s}' 의 태그가 정답과 달라요\n  예측 {_pred}\n  정답 {_g.split()}"
_unk = _hmm.tag("이 텀블러 안 에 빨대 가 있 어요".split())
assert _unk[1] == "NOUN" and _unk[2] == "NOUN" and _unk[4] == "NOUN", f"tag: 처음 보는 단어(텀블러, 빨대)는 <unk> 로 처리하고 문맥으로 명사를 맞혀야 합니다: {_unk}"
print("✅ 모든 테스트 통과!")
