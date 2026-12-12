"""비터비 알고리즘으로 HMM 품사 태깅하기.

세 가지 태거를 비교합니다.
  1) 단어별 최빈 태그: 문맥을 전혀 보지 않음
  2) 왼쪽부터 탐욕적으로: 앞 태그만 보고 한 단어씩 확정
  3) 비터비: 문장 전체에서 확률이 가장 큰 태그 열을 정확히 찾음
"""

import itertools
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

# ---- HMM 학습 (01 예제와 같음) --------------------------------------------------
lines = (Path(__file__).parent.parent / "tagged_corpus.txt").read_text(encoding="utf-8").strip().split("\n")
corpus = [[tuple(tok.rsplit("/", 1)) for tok in line.split()] for line in lines]
TAGS = sorted({t for s in corpus for _, t in s})
T = len(TAGS)
ti = {t: i for i, t in enumerate(TAGS)}
vocab = sorted({w for s in corpus for w, _ in s}) + ["<unk>"]
wi = {w: j for j, w in enumerate(vocab)}

alpha = 0.1
start, trans, emit = np.zeros(T), np.zeros((T, T)), np.zeros((T, len(vocab)))
word_tag: dict[str, Counter] = defaultdict(Counter)
for sent in corpus:
    tags = [ti[t] for _, t in sent]
    start[tags[0]] += 1
    for a, b in zip(tags, tags[1:]):
        trans[a, b] += 1
    for w, t in sent:
        emit[ti[t], wi[w]] += 1
        word_tag[w][t] += 1
log_start = np.log((start + alpha) / (start.sum() + alpha * T))
log_trans = np.log((trans + alpha) / (trans.sum(axis=1, keepdims=True) + alpha * T))
log_emit = np.log((emit + alpha) / (emit.sum(axis=1, keepdims=True) + alpha * len(vocab)))


def ids(words: list[str]) -> list[int]:
    return [wi.get(w, wi["<unk>"]) for w in words]


# ---- 세 가지 태거 --------------------------------------------------------------
def most_frequent(words: list[str]) -> list[str]:
    return [word_tag[w].most_common(1)[0][0] if w in word_tag else "NOUN" for w in words]


def greedy(words: list[str]) -> list[str]:
    out, prev = [], None
    for o in ids(words):
        score = (log_start if prev is None else log_trans[prev]) + log_emit[:, o]
        prev = int(score.argmax())  # 지금 가장 좋아 보이는 태그로 확정하고 다시 돌아보지 않는다
        out.append(prev)
    return [TAGS[i] for i in out]


def viterbi(words: list[str], verbose: bool = False) -> list[str]:
    obs = ids(words)
    n = len(obs)
    V = np.zeros((n, T))  # V[i, t] = i번째 단어가 태그 t 일 때, 여기까지 오는 최선 경로의 로그 확률
    back = np.zeros((n, T), dtype=int)  # 그 최선 경로에서 바로 앞 태그
    V[0] = log_start + log_emit[:, obs[0]]
    for i in range(1, n):
        cand = V[i - 1][:, None] + log_trans  # cand[앞 태그, 지금 태그]
        back[i] = cand.argmax(axis=0)
        V[i] = cand.max(axis=0) + log_emit[:, obs[i]]
    best = [int(V[-1].argmax())]
    for i in range(n - 1, 0, -1):  # 역추적: 끝에서부터 back 포인터를 따라간다
        best.append(int(back[i, best[-1]]))
    best.reverse()
    if verbose:
        print("    격자(trellis): 각 칸 = 그 태그로 끝나는 최선 경로의 로그 확률")
        print("    " + " " * 6 + "".join(f"{w:>8}" for w in words))
        for t in range(T):
            row = "".join(f"{V[i, t]:7.1f}" + ("*" if best[i] == t else " ") for i in range(n))
            print(f"    {TAGS[t]:<6}{row}")
        print("    (* = 역추적으로 고른 최선 경로)")
    return [TAGS[i] for i in best]


TESTS = [
    ("가방 안 에 카드 가 있 어요", "NOUN NOUN JOSA NOUN JOSA ADJ EOMI"),
    ("포인트 안 쌓이 어요", "NOUN ADV VERB EOMI"),
    ("이 상자 안 에 이 카드 가 있 어요", "DET NOUN NOUN JOSA DET NOUN JOSA ADJ EOMI"),
    ("가게 에 가 어서 환불 하 었 어요", "NOUN JOSA VERB EOMI NOUN VERB EOMI EOMI"),
    ("냉장고 안 이 비 어 있 어요", "NOUN NOUN JOSA VERB EOMI VERB EOMI"),
    ("이 쿠폰 이 안 보이 어요", "DET NOUN JOSA ADV VERB EOMI"),
    ("환불 안 되 나요", "NOUN ADV VERB EOMI"),
]

print("=== 1. 세 태거 비교 (X = 틀린 태그) ===")
total = Counter()
for sent, gold in TESTS:
    words, gold = sent.split(), gold.split()
    print(f"  {sent}")
    for name, fn in [("최빈 태그", most_frequent), ("탐욕적", greedy), ("비터비", viterbi)]:
        pred = fn(words)
        total[name] += sum(p == g for p, g in zip(pred, gold))
        shown = " ".join(p if p == g else f"X{p}" for p, g in zip(pred, gold))
        print(f"    {name:<6} {shown}")
n_tok = sum(len(g.split()) for _, g in TESTS)
print("\n  토큰 정확도:", ", ".join(f"{k} {v}/{n_tok}" for k, v in total.items()), "\n")

print("=== 2. 비터비 격자 들여다보기: '가방 안 에 카드 가 있 어요' ===")
viterbi("가방 안 에 카드 가 있 어요".split(), verbose=True)
print("  → '안' 열만 보면 ADV 가 NOUN 보다 점수가 높습니다(탐욕적 태거는 여기서 ADV 로 확정해 버립니다).")
print("    하지만 다음 '에' 는 조사로만 나오고, ADV→JOSA 전이는 거의 0, NOUN→JOSA 는 0.69 입니다.")
print("    비터비는 '에' 열을 계산할 때 앞 태그 후보를 모두 비교하므로, 역추적에서 '안'=NOUN 이 선택됩니다.\n")

print("=== 3. 왜 비터비인가: 모든 경로를 세는 것과 비교 ===")
words = "이 상자 안 에 이 카드 가 있 어요".split()
t0 = time.perf_counter()
best_score, best_path = -np.inf, None
sub = words[:6]  # 9단어 전체는 7^9 ≈ 4천만 경로라 전수 조사가 너무 느리므로 앞 6단어만
obs = ids(sub)
for path in itertools.product(range(T), repeat=len(sub)):
    s = log_start[path[0]] + log_emit[path[0], obs[0]]
    for i in range(1, len(sub)):
        s += log_trans[path[i - 1], path[i]] + log_emit[path[i], obs[i]]
    if s > best_score:
        best_score, best_path = s, path
t1 = time.perf_counter()
vit = viterbi(sub)
t2 = time.perf_counter()
print(f"  단어 {len(sub)}개, 태그 {T}개 → 가능한 태그 열 {T ** len(sub):,}개")
print(f"  전수 조사: {[TAGS[i] for i in best_path]}  ({t1 - t0:.2f}초)")
print(f"  비터비   : {vit}  ({(t2 - t1) * 1000:.2f}ms)")
print(f"  → 결과는 같고, 계산량은 T^n = {T ** len(sub):,} 대 n·T² = {len(sub) * T * T} 입니다.")
