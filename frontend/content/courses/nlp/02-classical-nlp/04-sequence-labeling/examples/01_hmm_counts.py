"""HMM 의 두 표(전이 확률, 방출 확률)를 품사 태깅 말뭉치에서 세어 만듭니다.

tagged_corpus.txt: 고객 문의 60문장을 형태소/품사 로 표시한 말뭉치
  품사(태그) 7종: NOUN 명사, VERB 동사, ADJ 형용사, ADV 부사, DET 관형사, JOSA 조사, EOMI 어미
"""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

lines = (Path(__file__).parent.parent / "tagged_corpus.txt").read_text(encoding="utf-8").strip().split("\n")
corpus = [[tuple(tok.rsplit("/", 1)) for tok in line.split()] for line in lines]
print(f"{len(corpus)}문장, {sum(map(len, corpus))}토큰")
print("예:", corpus[10], "\n")

# ---- 1. 같은 형태가 여러 품사로 쓰인다 -------------------------------------------
word_tags: dict[str, Counter] = defaultdict(Counter)
for sent in corpus:
    for w, t in sent:
        word_tags[w][t] += 1
print("=== 1. 품사가 하나로 정해지지 않는 형태소 ===")
for w, c in sorted(word_tags.items(), key=lambda kv: -sum(kv[1].values())):
    if len(c) > 1:
        print(f"  {w:<3} {dict(c)}")
amb = sum(1 for s in corpus for w, _ in s if len(word_tags[w]) > 1)
print(f"  → 전체 토큰의 {amb / sum(map(len, corpus)):.0%} 가 중의적인 형태소입니다.\n")

# ---- 2. 전이 확률 P(태그 | 앞 태그) ---------------------------------------------
TAGS = sorted({t for s in corpus for _, t in s})
T = len(TAGS)
ti = {t: i for i, t in enumerate(TAGS)}
start = np.zeros(T)
trans = np.zeros((T, T))
for sent in corpus:
    tags = [ti[t] for _, t in sent]
    start[tags[0]] += 1
    for a, b in zip(tags, tags[1:]):
        trans[a, b] += 1

alpha = 0.1  # 못 본 전이에도 작은 확률
P_start = (start + alpha) / (start.sum() + alpha * T)
P_trans = (trans + alpha) / (trans.sum(axis=1, keepdims=True) + alpha * T)

print("=== 2. 전이 확률 P(다음 태그 | 앞 태그) — 행 합이 1 ===")
print("        " + "".join(f"{t:>6}" for t in TAGS))
print(f"{'<s>':<8}" + "".join(f"{p:6.2f}" for p in P_start))
for i, t in enumerate(TAGS):
    print(f"{t:<8}" + "".join(f"{p:6.2f}" for p in P_trans[i]))
print("  → 명사 다음엔 조사, 조사 다음엔 명사·동사·부사. 관형사(DET) 다음은 거의 항상 명사입니다.\n")

# ---- 3. 방출 확률 P(단어 | 태그) ------------------------------------------------
vocab = sorted(word_tags) + ["<unk>"]
wi = {w: j for j, w in enumerate(vocab)}
emit = np.zeros((T, len(vocab)))
for sent in corpus:
    for w, t in sent:
        emit[ti[t], wi[w]] += 1
P_emit = (emit + alpha) / (emit.sum(axis=1, keepdims=True) + alpha * len(vocab))
print("=== 3. 방출 확률 P(단어 | 태그) — 태그별 상위 단어 ===")
for i, t in enumerate(TAGS):
    top = np.argsort(-P_emit[i])[:5]
    print(f"  {t:<5} " + ", ".join(f"{vocab[j]} {P_emit[i, j]:.2f}" for j in top))
print("\n각 태그의 방출 확률 합:", P_emit.sum(axis=1).round(6))

print("\n=== 4. 중의적인 형태소: 방출 확률만 보면 ===")
for w in ["이", "안", "가"]:
    probs = {t: P_emit[ti[t], wi[w]] for t in TAGS if word_tags[w][t] > 0}
    print(f"  {w}: " + ", ".join(f"P({w}|{t})={p:.3f}" for t, p in probs.items()))
print("  → '안' 은 P(안|ADV) 가 더 크지만, '상자 안에' 에서는 명사입니다. 앞뒤 태그(전이)를 함께 봐야 합니다.")
