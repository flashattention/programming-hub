"""지역·전역·벡터 검색 도구를 가진 리서치 에이전트 루프."""

import re

import networkx as nx
from hublab import llm

TRIPLES = [
    ("대성전자", "SUPPLIES", "BR-7"),
    ("BR-7", "USED_IN", "충전기 X200"),
    ("한빛물류", "OPERATES", "서울창고"),
    ("서울창고", "CAUSED", "배송 지연"),
]

DOCS = {
    "doc:1#c1": "대성전자는 한빛마켓에 BR-7을 공급한다.",
    "doc:1#c2": "지난 분기 서울창고에서 배송 지연이 발생했다.",
    "doc:2#c1": "충전기 X200의 반품이 증가했다.",
}

SUMMARIES = {
    "C1": "대성전자와 BR-7, 충전기 X200의 공급·사용 관계가 묶여 있다.",
    "C2": "한빛물류와 서울창고의 운영·배송 지연 관계가 묶여 있다.",
}

g = nx.Graph()
for subject, relation, obj in TRIPLES:
    g.add_edge(subject, obj, relation=relation, source="doc:1")


def tokens(text):
    return {w for w in re.split(r"[^0-9A-Za-z가-힣]+", text.lower()) if len(w) >= 2}


def local_search(entity, hops=1):
    if entity not in g:
        return []
    seen = {entity}
    frontier = {entity}
    for _ in range(hops):
        nxt = set()
        for node in frontier:
            for neighbor in g.neighbors(node):
                if neighbor not in seen:
                    seen.add(neighbor)
                    nxt.add(neighbor)
        frontier = nxt
    return [
        {"fact": f"{a} -[{d['relation']}]-> {b}", "source": d.get("source")}
        for a, b, d in g.edges(data=True)
        if a in seen and b in seen
    ]


def global_search(query, top_k=2):
    q = tokens(query)
    ranked = sorted(SUMMARIES.items(), key=lambda pair: (-len(q & tokens(pair[1])), pair[0]))
    return [{"community": cid, "summary": text} for cid, text in ranked[:top_k]]


def vector_search(query, top_k=2):
    q = tokens(query)
    ranked = sorted(DOCS.items(), key=lambda pair: (-len(q & tokens(pair[1])), pair[0]))
    return [{"id": cid, "text": text} for cid, text in ranked[:top_k]]


TOOLS = [
    {
        "name": "local_search",
        "description": "엔티티 주변의 관계를 찾는다. 엔티티가 명확할 때 사용한다.",
        "input_schema": {
            "type": "object",
            "properties": {"entity": {"type": "string"}, "hops": {"type": "integer", "default": 1}},
            "required": ["entity"],
        },
    },
    {
        "name": "global_search",
        "description": "커뮤니티 요약으로 전체 주제를 본다. 원인·트렌드 질문에 사용한다.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "vector_search",
        "description": "문서 청크에서 정확한 문구를 찾는다.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
]

IMPL = {"local_search": local_search, "global_search": global_search, "vector_search": vector_search}

MOCK = [
    {"tool": "local_search", "input": {"entity": "BR-7", "hops": 1}},
    {"tool": "global_search", "input": {"query": "공급망 리스크 원인"}},
    {"tool": "vector_search", "input": {"query": "배송 지연"}},
    "BR-7은 대성전자가 공급하며 충전기 X200에 사용됩니다 [local:BR-7]. "
    "공급망 리스크는 서울창고의 배송 지연과 관련됩니다 [C2][doc:1#c2].",
]


def run(question, max_steps=4):
    messages = [{"role": "user", "content": question}]
    trace = []
    for step in range(max_steps):
        r = llm.chat(messages, tools=TOOLS, mock=MOCK)
        if not r.tool_calls:
            return r.text, trace
        messages.append(r.to_message())
        for call in r.tool_calls:
            result = IMPL[call.name](**call.input)
            trace.append({"step": step + 1, "tool": call.name, "input": call.input, "result": result})
            messages.append(llm.tool_result(call, result))
    return "예산을 초과했습니다.", trace


answer, trace = run("BR-7 공급망 리스크의 원인은?")

print("[1] 궤적")
for item in trace:
    print(f"  step {item['step']}: {item['tool']}({item['input']})")
    for row in item["result"]:
        print(f"    - {row}")

print("\n[2] 답변")
print(" ", answer)

print("\n[3] 읽을 것")
print("  - 엔티티가 명확하면 local, 전체 원인은 global, 정확한 문구는 vector를 쓴다.")
print("  - 도구 결과에 출처 ID가 있어야 답변 인용을 만들 수 있다.")
print("  - 도구 설명에 사용 조건을 적어야 모델이 덜 헷갈린다.")
print("  - 실제 시스템에서는 스텝·토큰·시간 예산을 함께 검사한다.")
