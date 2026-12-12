"""실습: 벡터 DB 후보를 필수 조건과 가중 점수로 평가하기

1. passes_hard(requirements, candidate) -> bool
   requirements["hard"] 의 모든 (키, 값) 쌍에 대해
   candidate["hard"][키] 가 같은 값이면 True.
   하나라도 다르거나 없으면 False.

2. weighted_score(weights, scores) -> float
   weights 의 각 키에 대해 weights[키] * scores[키] 를 더해
   소수점 셋째 자리에서 반올림한 값을 돌려준다.

3. rank_candidates(requirements, candidates) -> list[tuple[str, float]]
   필수 조건을 통과한 후보만 남기고, 점수 내림차순으로 정렬한다.
   점수가 같으면 이름 오름차순.

힌트: sum(... for ... in ...) 과 sorted(key=...) 를 사용합니다.
"""

REQUIREMENTS = {
    "hard": {"managed_or_single_node": True, "metadata_filter": True},
    "weights": {"ops": 0.30, "filter": 0.25, "hybrid": 0.20, "cost": 0.15, "scale": 0.10},
}

CANDIDATES = [
    {"name": "library-a", "hard": {"managed_or_single_node": True, "metadata_filter": False},
     "scores": {"ops": 1, "filter": 1, "hybrid": 2, "cost": 5, "scale": 2}},
    {"name": "embedded-b", "hard": {"managed_or_single_node": True, "metadata_filter": True},
     "scores": {"ops": 5, "filter": 3, "hybrid": 2, "cost": 5, "scale": 1}},
    {"name": "dedicated-c", "hard": {"managed_or_single_node": True, "metadata_filter": True},
     "scores": {"ops": 4, "filter": 5, "hybrid": 4, "cost": 3, "scale": 5}},
]


def passes_hard(requirements: dict, candidate: dict) -> bool:
    hard = candidate.get("hard", {})
    return all(hard.get(key) == value for key, value in requirements["hard"].items())


def weighted_score(weights: dict, scores: dict) -> float:
    total = sum(weight * scores[key] for key, weight in weights.items())
    return round(total, 3)


def rank_candidates(requirements: dict, candidates: list[dict]) -> list[tuple[str, float]]:
    rows = []
    for candidate in candidates:
        if not passes_hard(requirements, candidate):
            continue
        rows.append((candidate["name"], weighted_score(requirements["weights"], candidate["scores"])))
    return sorted(rows, key=lambda row: (-row[1], row[0]))


if __name__ == "__main__":
    print("필수 조건:", [(c["name"], passes_hard(REQUIREMENTS, c)) for c in CANDIDATES])
    print("순위:", rank_candidates(REQUIREMENTS, CANDIDATES))

    # ------------------------------------------------------------------ 자가 채점
    req = {
        "hard": {"on_prem": True, "filter": True},
        "weights": {"quality": 0.5, "cost": 0.3, "ops": 0.2},
    }
    a = {"name": "a", "hard": {"on_prem": True, "filter": True}, "scores": {"quality": 5, "cost": 3, "ops": 4}}
    b = {"name": "b", "hard": {"on_prem": True, "filter": False}, "scores": {"quality": 5, "cost": 5, "ops": 5}}
    c = {"name": "c", "hard": {"on_prem": True, "filter": True}, "scores": {"quality": 4, "cost": 5, "ops": 3}}

    assert passes_hard(req, a) is True, "모든 필수 조건을 만족하면 True 여야 합니다"
    assert passes_hard(req, b) is False, "filter=False 인 후보는 탈락해야 합니다"
    assert passes_hard({"hard": {"x": True}}, {"hard": {}}) is False, "조건 키가 없으면 탈락해야 합니다"

    assert weighted_score({"q": 0.5, "c": 0.5}, {"q": 4, "c": 2}) == 3.0, "가중 합이 3.0 이어야 합니다"
    assert weighted_score({"q": 1.0}, {"q": 4.444}) == 4.444, "소수점 셋째 자리 반올림을 지켜야 합니다"
    assert weighted_score({"a": 0.1, "b": 0.2}, {"a": 1, "b": 1}) == 0.3, "0.300 처럼 떨어져야 합니다"

    ranked = rank_candidates(req, [a, b, c])
    assert [name for name, _ in ranked] == ["a", "c"], f"b 는 필수 조건 탈락, a 가 c 보다 높아야 합니다: {ranked}"
    assert ranked[0][1] == 4.2, f"a 의 점수는 0.5*5 + 0.3*3 + 0.2*4 = 4.2: {ranked}"

    tie = [
        {"name": "z", "hard": {"x": True}, "scores": {"s": 3}},
        {"name": "y", "hard": {"x": True}, "scores": {"s": 3}},
    ]
    tie_ranked = rank_candidates({"hard": {"x": True}, "weights": {"s": 1.0}}, tie)
    assert [name for name, _ in tie_ranked] == ["y", "z"], f"동점이면 이름 오름차순: {tie_ranked}"

    print("✅ 모든 테스트 통과!")
