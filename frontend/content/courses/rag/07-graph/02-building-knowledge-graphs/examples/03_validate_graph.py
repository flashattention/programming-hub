"""추출된 트리플을 스키마·신뢰도·중복 기준으로 검증한다.

검증을 통과한 트리플만 그래프에 적재하고, 나머지는 이유와 함께 검토 큐로 보낸다.
"""

ALLOWED_RELATIONS = {"SUPPLIES", "USES", "IN_CATEGORY"}
MIN_CONFIDENCE = 0.6

TRIPLES = [
    {"s": "대성전자", "r": "SUPPLIES", "o": "BR-7", "conf": 0.93, "src": "doc:1"},
    {"s": "대성전자", "r": "SUPPLIES", "o": "BR-7", "conf": 0.88, "src": "doc:7"},
    {"s": "충전기 X200", "r": "USES", "o": "BR-7", "conf": 0.90, "src": "doc:1"},
    {"s": "충전기 X200", "r": "LIKES", "o": "BR-7", "conf": 0.80, "src": "doc:2"},
    {"s": "대성전자", "r": "SUPPLIES", "o": "대성전자", "conf": 0.70, "src": "doc:3"},
    {"s": "한빛물산", "r": "SUPPLIES", "o": "A-1", "conf": 0.42, "src": "doc:4"},
    {"s": "", "r": "USES", "o": "BR-7", "conf": 0.75, "src": "doc:5"},
    {"s": "충전기 X200", "r": "IN_CATEGORY", "o": "전원", "conf": 0.87, "src": "doc:1"},
]


def validate(t: dict) -> str | None:
    if t["r"] not in ALLOWED_RELATIONS:
        return "허용되지 않은 관계 유형"
    if not t["s"].strip() or not t["o"].strip():
        return "주어 또는 목적어가 비었습니다"
    if t["s"] == t["o"]:
        return "자기 자신과의 관계입니다"
    if t["conf"] < MIN_CONFIDENCE:
        return "신뢰도가 임계값보다 낮습니다"
    return None


accepted: dict[tuple[str, str, str], dict] = {}
rejected = []
for t in TRIPLES:
    reason = validate(t)
    if reason:
        rejected.append((t, reason))
        continue
    key = (t["s"], t["r"], t["o"])
    if key in accepted:
        accepted[key]["sources"].add(t["src"])
        accepted[key]["conf"] = max(accepted[key]["conf"], t["conf"])
    else:
        accepted[key] = {"s": t["s"], "r": t["r"], "o": t["o"], "conf": t["conf"], "sources": {t["src"]}}

print("[1] 적재할 트리플")
for key, t in accepted.items():
    print(f"  ({t['s']})-[:{t['r']}]->({t['o']}) conf={t['conf']:.2f} sources={sorted(t['sources'])}")

print("\n[2] 검토 큐로 보낼 트리플")
for t, reason in rejected:
    print(f"  ({t['s'] or '빈 값'})-[:{t['r']}]->({t['o'] or '빈 값'}) — {reason}")

print("\n[3] 중복 제거 결과")
print(f"  입력 {len(TRIPLES)}건 → 적재 {len(accepted)}건, 거부 {len(rejected)}건")
print("  같은 트리플은 하나로 합치고 출처를 모았다. 출처가 여럿이면 삭제에 주의해야 한다.")

print("\n[읽을 것]")
print("  - 스키마 검증은 LLM이 만든 자유로운 관계를 막는 첫 관문이다.")
print("  - 신뢰도 임계값은 데이터와 사용 사례에 맞춰 조정한다. 여기서는 설명을 위해 0.6을 썼다.")
print("  - 거부된 트리플을 버리지 않고 이유와 함께 남기면 프롬프트 개선에 쓸 수 있다.")
