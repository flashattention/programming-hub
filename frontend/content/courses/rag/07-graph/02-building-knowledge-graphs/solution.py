"""실습: 지식 그래프 구축의 정규화·엔티티 해석·검증

1. normalize_name(name) -> str
   소문자로 바꾸고, 법인 접미사 "(주)", "㈜", "주식회사"를 제거한 뒤
   공백·하이픈·밑줄·마침표·쉼표를 모두 없앤 문자열을 돌려준다.
   예: "(주)대성 전자" -> "대성전자"

2. resolve_entities(names, alias_pairs) -> dict[str, str]
   names 의 각 이름을 normalize_name 으로 바꾼 뒤, alias_pairs 의 쌍을 같은 그룹으로 묶는다.
   반환값은 {정규화된 이름: 대표 이름} 이다.
   대표 이름은 names 순서에서 그 그룹에 처음 등장한 정규화 이름으로 정한다.

3. validate_triples(triples, allowed_relations, min_confidence=0.6)
      -> tuple[list[dict], list[tuple[dict, str]]]
   각 트리플은 {"s": str, "r": str, "o": str, "conf": float, "src": str} 형태다.
   - 관계 유형이 allowed_relations 에 없으면 거부
   - 주어나 목적어가 비었으면 거부
   - 주어와 목적어가 같으면 거부
   - conf 가 min_confidence 보다 작으면 거부
   - 같은 (s, r, o) 가 이미 통과했으면 "중복"으로 거부
   통과한 트리플 리스트와 (트리플, 이유) 리스트를 돌려준다.

힌트: 유니온 파인드의 parent 딕셔너리를 만들고 find/union 을 구현합니다.
"""

import re


def normalize_name(name: str) -> str:
    s = name.lower().strip()
    for token in ("(주)", "㈜", "주식회사"):
        s = s.replace(token, "")
    return re.sub(r"[\s\-_.,]+", "", s)


def _find(parent: dict[str, str], x: str) -> str:
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def _union(parent: dict[str, str], a: str, b: str) -> None:
    ra, rb = _find(parent, a), _find(parent, b)
    if ra != rb:
        parent[rb] = ra


def resolve_entities(names: list[str], alias_pairs: list[tuple[str, str]]) -> dict[str, str]:
    keys = [normalize_name(n) for n in names]
    parent = {k: k for k in keys}
    for a, b in alias_pairs:
        ka, kb = normalize_name(a), normalize_name(b)
        if ka in parent and kb in parent:
            _union(parent, ka, kb)

    groups: dict[str, list[str]] = {}
    for key in keys:
        groups.setdefault(_find(parent, key), []).append(key)

    canonical: dict[str, str] = {}
    for key in keys:
        root = _find(parent, key)
        if root not in canonical:
            canonical[root] = key
    return {key: canonical[_find(parent, key)] for key in keys}


def validate_triples(
    triples: list[dict],
    allowed_relations: set[str],
    min_confidence: float = 0.6,
) -> tuple[list[dict], list[tuple[dict, str]]]:
    valid = []
    rejected = []
    seen = set()
    for t in triples:
        s, r, o = t.get("s", ""), t.get("r", ""), t.get("o", "")
        if r not in allowed_relations:
            rejected.append((t, "허용되지 않은 관계 유형"))
        elif not s.strip() or not o.strip():
            rejected.append((t, "주어 또는 목적어가 비었습니다"))
        elif s == o:
            rejected.append((t, "자기 자신과의 관계입니다"))
        elif t.get("conf", 0) < min_confidence:
            rejected.append((t, "신뢰도가 임계값보다 낮습니다"))
        elif (s, r, o) in seen:
            rejected.append((t, "중복"))
        else:
            seen.add((s, r, o))
            valid.append(t)
    return valid, rejected


if __name__ == "__main__":
    print(normalize_name("(주)대성 전자"))
    print(resolve_entities(["김민수", "Kim Min-su", "이영희"], [("김민수", "Kim Min-su")]))

    # ------------------------------------------------------------------ 자가 채점
    assert normalize_name("(주)대성 전자") == "대성전자", "법인 접미사와 공백을 제거해야 합니다"
    assert normalize_name("대성전자㈜") == "대성전자", "㈜ 도 제거해야 합니다"
    assert normalize_name("  Kim Min-su  ") == "kimminsu", "소문자화 후 공백·하이픈을 제거합니다"
    assert normalize_name("주식회사 한빛_물산.") == "한빛물산", "주식회사·밑줄·마침표를 제거합니다"

    names = ["김민수", "Kim Min-su", "이영희", "(주)대성전자", "대성 전자", "Daesung Electronics"]
    mapping = resolve_entities(names, [("김민수", "Kim Min-su")])
    assert mapping["김민수"] == "김민수", "먼저 등장한 이름이 대표가 됩니다"
    assert mapping["kimminsu"] == "김민수", "별칭은 대표 이름으로 매핑됩니다"
    assert mapping["이영희"] == "이영희", "별칭이 없으면 자기 자신이 대표입니다"
    assert mapping["대성전자"] == "대성전자", "정규화 후 같은 이름은 자동으로 묶입니다"
    assert mapping["daesungelectronics"] == "daesungelectronics", "번역 이름은 규칙만으로 합쳐지지 않습니다"

    alias_map = resolve_entities(["A", "B", "C"], [("A", "C"), ("B", "C")])
    assert alias_map["a"] == alias_map["b"] == alias_map["c"] == "a", "전이 관계도 하나의 그룹이 됩니다"

    triples = [
        {"s": "대성전자", "r": "SUPPLIES", "o": "BR-7", "conf": 0.9, "src": "doc:1"},
        {"s": "대성전자", "r": "SUPPLIES", "o": "BR-7", "conf": 0.8, "src": "doc:2"},
        {"s": "충전기", "r": "LIKES", "o": "BR-7", "conf": 0.9, "src": "doc:1"},
        {"s": "충전기", "r": "USES", "o": "", "conf": 0.9, "src": "doc:1"},
        {"s": "충전기", "r": "USES", "o": "충전기", "conf": 0.9, "src": "doc:1"},
        {"s": "한빛", "r": "USES", "o": "BR-7", "conf": 0.3, "src": "doc:2"},
        {"s": "충전기", "r": "USES", "o": "BR-7", "conf": 0.7, "src": "doc:3"},
    ]
    valid, rejected = validate_triples(triples, {"SUPPLIES", "USES"}, min_confidence=0.6)
    assert len(valid) == 2, f"통과는 두 건이어야 합니다: {valid}"
    assert valid[0]["s"] == "대성전자" and valid[1]["o"] == "BR-7", f"유효한 트리플: {valid}"
    reasons = [reason for _, reason in rejected]
    assert "중복" in reasons, "같은 트리플은 중복으로 거부합니다"
    assert "허용되지 않은 관계 유형" in reasons, "스키마에 없는 관계는 거부합니다"
    assert "주어 또는 목적어가 비었습니다" in reasons, "빈 목적어는 거부합니다"
    assert "자기 자신과의 관계입니다" in reasons, "자기 루프는 거부합니다"
    assert "신뢰도가 임계값보다 낮습니다" in reasons, "낮은 신뢰도는 거부합니다"
    assert all(isinstance(item, tuple) and len(item) == 2 for item in rejected), "거부 사유를 함께 남깁니다"

    print("✅ 모든 테스트 통과!")
