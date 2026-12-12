"""요구사항을 필수 조건과 가중 점수로 나눠 후보 순위를 낸다.

점수는 정답이 아니라 판단의 기록이다. 가중치를 바꿔 민감도를 확인한다.
"""

REQUIREMENTS = {
    "hard": {"managed_or_single_node": True, "metadata_filter": True},
    "weights": {"ops": 0.30, "filter": 0.25, "hybrid": 0.20, "cost": 0.15, "scale": 0.10},
}

CANDIDATES = [
    {
        "name": "library-a",
        "hard": {"managed_or_single_node": True, "metadata_filter": False},
        "scores": {"ops": 1, "filter": 1, "hybrid": 2, "cost": 5, "scale": 2},
    },
    {
        "name": "embedded-b",
        "hard": {"managed_or_single_node": True, "metadata_filter": True},
        "scores": {"ops": 5, "filter": 3, "hybrid": 2, "cost": 5, "scale": 1},
    },
    {
        "name": "dedicated-c",
        "hard": {"managed_or_single_node": True, "metadata_filter": True},
        "scores": {"ops": 4, "filter": 5, "hybrid": 4, "cost": 3, "scale": 5},
    },
    {
        "name": "extension-d",
        "hard": {"managed_or_single_node": True, "metadata_filter": True},
        "scores": {"ops": 3, "filter": 4, "hybrid": 3, "cost": 4, "scale": 3},
    },
]


def passes_hard(requirements, candidate):
    return all(candidate["hard"].get(key) == value for key, value in requirements["hard"].items())


def weighted_score(weights, scores):
    return round(sum(weights[key] * scores[key] for key in weights), 3)


def rank_candidates(requirements, candidates):
    rows = []
    for c in candidates:
        if not passes_hard(requirements, c):
            continue
        rows.append((c["name"], weighted_score(requirements["weights"], c["scores"])))
    return sorted(rows, key=lambda row: (-row[1], row[0]))


print("[1] 필수 조건 통과 여부")
for c in CANDIDATES:
    ok = passes_hard(REQUIREMENTS, c)
    print(f"  {c['name']:<12} {'통과' if ok else '탈락'}")

print("\n[2] 기본 가중치 순위")
for rank, (name, score) in enumerate(rank_candidates(REQUIREMENTS, CANDIDATES), 1):
    print(f"  {rank}. {name:<12} {score:.3f}")

print("\n[3] 가중치 민감도 — 운영 편의 가중치를 바꿔 본다")
base = REQUIREMENTS["weights"]
for ops_weight in (0.10, 0.30, 0.50):
    weights = dict(base)
    weights["ops"] = ops_weight
    # 합이 1이 되도록 나머지 항목을 비례 축소한다.
    rest = sum(v for k, v in base.items() if k != "ops")
    for k in weights:
        if k != "ops":
            weights[k] = base[k] * (1 - ops_weight) / rest
    ranked = rank_candidates({**REQUIREMENTS, "weights": weights}, CANDIDATES)
    print(f"  ops={ops_weight:.2f} → " + " > ".join(name for name, _ in ranked))

print("""
[4] 읽을 것
 - library-a 는 비용 점수가 가장 높지만 메타데이터 필터가 없어 필수 조건에서 탈락한다.
   점수로는 살릴 수 없는 조건이 있다는 것이 핵심이다.
 - embedded-b 는 운영이 단순하지만 확장성 점수가 낮다. 데이터가 커지면 순위가 내려간다.
 - 운영 편의 가중치를 0.5까지 올리면 embedded-b 가 1위로 올라온다.
   순위가 쉽게 뒤집히는 항목은 아직 검증이 부족하다는 신호다.
 - 가중치는 팀마다 다르다. 남의 표를 그대로 쓰지 말고 우리 요구로 다시 계산한다.""")
