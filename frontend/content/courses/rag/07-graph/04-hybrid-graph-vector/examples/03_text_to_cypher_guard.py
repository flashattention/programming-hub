"""text-to-Cypher 결과를 실행 전에 검증한다.

LLM이 만든 질의를 그대로 실행하지 않고, 읽기 전용·허용 유형·행 수 제한을 확인한다.
"""

import re

from hublab import llm

ALLOWED_LABELS = {"Customer", "Order", "Supplier", "Part", "Product"}
ALLOWED_RELATIONS = {"PLACED", "CONTAINS", "SUPPLIES", "USES"}
FORBIDDEN = ("CREATE", "MERGE", "DELETE", "DETACH", "SET", "REMOVE", "DROP", "LOAD", "CALL")

SCHEMA_PROMPT = """사용 가능한 레이블: Customer, Order, Supplier, Part, Product
사용 가능한 관계: PLACED, CONTAINS, SUPPLIES, USES
읽기 전용 MATCH 질의만 작성하고 LIMIT 100 이하를 붙인다."""


def validate(cypher: str, max_limit: int = 100) -> tuple[bool, str]:
    upper = cypher.upper()
    for word in FORBIDDEN:
        if re.search(rf"\b{word}\b", upper):
            return False, f"금지된 키워드: {word}"
    if "MATCH" not in upper or "RETURN" not in upper:
        return False, "MATCH와 RETURN이 필요합니다"
    tokens = set(re.findall(r":([A-Za-z_]\w*)", cypher))
    unknown = tokens - ALLOWED_LABELS - ALLOWED_RELATIONS
    if unknown:
        return False, f"허용되지 않은 레이블·관계: {sorted(unknown)}"
    m = re.search(r"\bLIMIT\s+(\d+)", upper)
    if not m:
        return False, "LIMIT이 필요합니다"
    if int(m.group(1)) > max_limit:
        return False, f"LIMIT이 최대값 {max_limit}을 넘습니다"
    return True, "ok"


question = "최근 주문 10건의 고객과 주문 번호를 보여 줘"
generated = llm.chat(
    question,
    system=SCHEMA_PROMPT,
    mock="MATCH (c:Customer)-[:PLACED]->(o:Order) RETURN c.name, o.id LIMIT 10",
).text

print("[1] LLM이 만든 질의")
print(" ", generated)
ok, reason = validate(generated)
print("  검증:", "통과" if ok else f"거부 — {reason}")

print("\n[2] 여러 질의 검증")
cases = [
    "MATCH (c:Customer)-[:PLACED]->(o:Order) RETURN o.id LIMIT 10",
    "MATCH (c:Customer) DETACH DELETE c",
    "MATCH (s:Secret) RETURN s LIMIT 5",
    "MATCH (c:Customer) RETURN c",
    "MATCH (c:Customer) RETURN c LIMIT 10000",
    "MATCH (c:Customer) SET c.name = 'x' RETURN c LIMIT 5",
    "MATCH (s:Supplier)-[:SUPPLIES]->(p:Part) RETURN p.id LIMIT 20",
]
for q in cases:
    ok, reason = validate(q)
    print(f"  {'통과' if ok else '거부':<2}  {q}")
    if not ok:
        print(f"       이유: {reason}")

print("\n[3] 읽을 것")
print("  - 거부는 실패가 아니라 안전장치다. 검증 실패 시 벡터 검색이나 템플릿 질의로 폴백한다.")
print("  - LIMIT만으로는 부족하다. 실행 타임아웃과 반환 행 수 제한도 함께 둔다.")
print("  - 사용자 값을 질의 문자열에 이어 붙이지 말고 파라미터 바인딩을 쓴다.")
