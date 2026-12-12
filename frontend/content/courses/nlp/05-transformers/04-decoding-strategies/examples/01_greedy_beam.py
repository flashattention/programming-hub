"""Greedy와 빔 서치를 작은 탐색 트리에서 비교합니다.

각 접두사(prefix)마다 다음 토큰의 로그 확률을 돌려주는 가짜 모델을 씁니다.
"""

import numpy as np

np.set_printoptions(precision=3, suppress=True)


def log_softmax(x):
    x = np.asarray(x, dtype=float)
    x = x - x.max()
    return x - np.log(np.exp(x).sum())


# 접두사별 다음 토큰 로그 확률 (어휘: A, B, C, EOS)
# 마지막 토큰이 EOS(3)이면 종료로 봅니다.
TABLE = {
    (): np.array([0.0, -0.7, -1.6, -9.0]),
    (0,): np.array([-1.5, -0.2, -2.0, -9.0]),
    (1,): np.array([-2.0, -0.1, -1.2, -9.0]),
    (0, 1): np.array([-9.0, -9.0, -9.0, 0.0]),
    (0, 2): np.array([-9.0, -9.0, -9.0, 0.0]),
    (1, 0): np.array([-9.0, -9.0, -9.0, 0.0]),
    (1, 2): np.array([-9.0, -9.0, -9.0, 0.0]),
}
NAMES = ["A", "B", "C", "EOS"]


def next_logp(prefix):
    return TABLE.get(tuple(prefix), np.full(4, -9.0))


def greedy(max_len=2):
    prefix, score = [], 0.0
    for _ in range(max_len):
        lp = next_logp(prefix)
        i = int(np.argmax(lp))
        prefix.append(i)
        score += float(lp[i])
        if i == 3:
            break
    return prefix, score


def beam_search(width=2, max_len=2):
    beams = [([], 0.0)]
    for _ in range(max_len):
        cand = []
        for prefix, score in beams:
            lp = next_logp(prefix)
            for i in range(4):
                cand.append((prefix + [i], score + float(lp[i])))
        cand.sort(key=lambda x: -x[1])
        beams = cand[:width]
        if all(p[-1] == 3 for p, _ in beams):
            break
    return beams[0]


print("=== Greedy ===")
g_tokens, g_score = greedy()
print("토큰:", [NAMES[i] for i in g_tokens], "점수:", round(g_score, 3))

print("\n=== Beam search (width=2) ===")
b_tokens, b_score = beam_search(2)
print("토큰:", [NAMES[i] for i in b_tokens], "점수:", round(b_score, 3))
print("greedy 보다 높은 점수인가:", b_score > g_score)

print("\n=== 모든 2-step 시퀀스 점수 ===")
rows = []
for a in range(3):
    for b in range(3):
        s = float(next_logp([])[a] + next_logp([a])[b])
        rows.append((NAMES[a] + NAMES[b], s))
for name, s in sorted(rows, key=lambda x: -x[1]):
    print(f"  {name}: {s:.3f}")

print("\n빔 서치는 상위 후보를 유지하므로 A보다 B로 시작하는 더 좋은 경로를 찾습니다.")
