"""리서치 에이전트의 라우팅·도구 선택·인용을 골든셋으로 평가한다."""

import re

ENTITIES = {"BR-7", "대성전자", "서울창고"}
GLOBAL_WORDS = ("전체", "공통", "요약", "트렌드", "원인")

GOLDEN = [
    {"q": "BR-7 공급사는?", "route": "local", "tool": "local_search", "citation": "local:BR-7"},
    {"q": "대성전자와 BR-7의 관계", "route": "local", "tool": "local_search", "citation": "local:BR-7"},
    {"q": "전체 공급망 리스크 원인", "route": "global", "tool": "global_search", "citation": "C2"},
    {"q": "올해 주요 트렌드 요약", "route": "global", "tool": "global_search", "citation": "C2"},
    {"q": "반품 기간은?", "route": "vector", "tool": "vector_search", "citation": "doc:1#c1"},
]


def route(question):
    if any(entity in question for entity in ENTITIES):
        return "local"
    if any(word in question for word in GLOBAL_WORDS):
        return "global"
    return "vector"


TOOL_FOR_ROUTE = {"local": "local_search", "global": "global_search", "vector": "vector_search"}

ANSWERS = {
    "BR-7 공급사는?": "대성전자가 공급합니다 [local:BR-7].",
    "대성전자와 BR-7의 관계": "대성전자가 BR-7을 공급합니다 [local:BR-7].",
    "전체 공급망 리스크 원인": "배송 지연이 주요 원인입니다 [C2][doc:1#c2].",
    "올해 주요 트렌드 요약": "공급망과 물류가 핵심입니다 [C2].",
    "반품 기간은?": "반품은 7일 이내입니다 [doc:1#c1].",
}


def has_citation(answer, citation):
    return f"[{citation}]" in answer or f"[{citation}]" in answer.replace(" ", "")


rows = []
for item in GOLDEN:
    predicted = route(item["q"])
    tool = TOOL_FOR_ROUTE[predicted]
    citation_ok = has_citation(ANSWERS[item["q"]], item["citation"])
    rows.append((item, predicted, tool, citation_ok))

print("[1] 질문별 평가")
for item, predicted, tool, citation_ok in rows:
    print(f"  {item['q']:<20} route={predicted:<6} (기대 {item['route']}) "
          f"tool={tool} citation={citation_ok}")

route_acc = sum(pred == item["route"] for item, pred, _, _ in rows) / len(rows)
tool_acc = sum(tool == item["tool"] for item, _, tool, _ in rows) / len(rows)
cite_acc = sum(ok for _, _, _, ok in rows) / len(rows)

print("\n[2] 요약")
print(f"  라우팅 정확도: {route_acc:.2f}")
print(f"  도구 선택 정확도: {tool_acc:.2f}")
print(f"  인용 포함률: {cite_acc:.2f}")

print("\n[3] 실패 유형")
for item, predicted, tool, citation_ok in rows:
    if predicted != item["route"] or tool != item["tool"] or not citation_ok:
        print(f"  - {item['q']}: route={predicted}, tool={tool}, citation={citation_ok}")

print("\n[4] 읽을 것")
print("  - 라우팅·도구 선택·인용은 별개 지표다. 하나가 좋아도 다른 하나가 나쁠 수 있다.")
print("  - 전역 질문은 정답이 하나가 아니므로 rubric·인간 평가를 함께 쓴다.")
print("  - 골든셋은 실제 질문 로그로 계속 키운다.")
print("  - 이 예제는 설명용이다. 실제 평가는 더 큰 셋과 궤적 검증을 포함한다.")
