"""명제 단위 청킹 — 한 문장에 섞인 여러 사실을 원자적 사실로 나눈다.

문장 하나를 벡터 하나로 만들면 '전부 반품'과 '일부 반품'이라는 서로 다른 조건이
한 벡터에 섞인다. 질문이 어느 한쪽만 물어도 같은 벡터가 걸린다.
→ 문장을 참·거짓을 판별할 수 있는 최소 단위(명제)로 나눠 각각 색인한다.
"""

import re
from pathlib import Path

import numpy as np
from hublab import embed

md = Path("data/policy.md").read_text(encoding="utf-8")
sentences = [
    s.strip()
    for s in re.split(r"(?<=[.?!])\s+|\n+", md)
    if len(s.strip()) > 20 and not s.strip().startswith(("#", "|", "```"))
]

# 첫 번째: 쿠폰 문장을 직접 꺼내 명제로 나눈다
target = next(s for s in sentences if "쿠폰을 사용한 주문" in s)
print("[1] 원문 문장")
print("   ", target)

print("\n[2] 규칙 기반 명제 분해")
print("    접속 표지('지만', '고,', '며,')에서 끊고, 앞 조각의 주어를 보충한다.")
print("    실제 문서에서는 LLM에 '원자적 사실로 나누고 원문 문장 번호를 붙여라'고 지시하는 편이 낫다.")

# 장난감 분해기: 이 문장에 맞춘 규칙임을 분명히 한다
parts = re.split(r"(?<=지만),?\s*|(?<=고),\s*|(?<=며),\s*", target)
propositions = [p.strip(" ,.") + "." for p in parts if len(p.strip()) > 8]
# 생략된 주어 보충 (이 예제 문장에만 통하는 규칙)
propositions = [("쿠폰을 사용한 주문을 " + p if p.startswith("일부만") else p) for p in propositions]
for i, p in enumerate(propositions, 1):
    print(f"    {i}. {p}")

# 두 번째: 원문 문장과 명제를 함께 색인하고 검색 순위를 비교한다
chunks = sentences + propositions
vectors = embed.encode(chunks, backend="hash")  # 글자 겹침만 보는 목 검증용 임베딩


def rank(question: str, top: int = 3) -> list[tuple[float, str]]:
    q = embed.encode(question, kind="query", backend="hash")[0]
    scores = vectors @ q
    order = np.argsort(-scores)[:top]
    return [(float(scores[i]), chunks[i]) for i in order]


print("\n[3] 검색 순위 비교 (해시 목 임베딩 — 글자 겹침 기준)")
for q in ["일부만 반품하면 쿠폰은 다시 발급되나요?", "쿠폰 재발급 조건은?"]:
    print(f"\n    Q. {q}")
    for score, text in rank(q, 3):
        mark = "명제" if text in propositions else "원문"
        print(f"      {score:.3f} [{mark}] {text[:70]}")

print("""
[4] 읽을 것
 - 원문 문장은 '전부 반품'과 '일부 반품' 두 조건을 함께 담아, 어느 한쪽 질문에도
   비슷하게 걸린다. 명제는 조건 하나만 담아 질문과 정확히 맞물린다.
 - 대신 명제만 보면 '무엇의 일부인지', '어떤 쿠폰인지'가 사라진다.
   그래서 명제마다 원문 문장 ID, 절 제목, 문서 ID를 메타데이터로 붙여야 한다.
 - 명제 분해는 색인 비용이 드는 작업이다. 모든 문서에 적용하기 전에
   골든셋으로 recall@k가 실제로 오르는지 확인한다.""")
