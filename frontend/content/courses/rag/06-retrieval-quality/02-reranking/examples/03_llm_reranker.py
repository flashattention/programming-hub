"""LLM 리랭커 — 프롬프트, JSON 파싱, ID 검증, 폴백.

hublab.llm 의 Mock 응답을 사용해 네트워크 없이 결정적으로 실행한다.
실제 키가 있으면 같은 코드가 실제 모델을 호출한다.
"""

import json

from hublab import llm

CANDIDATES = [
    ("doc-0", "반품은 7일 이내에 신청할 수 있습니다."),
    ("doc-1", "교환은 14일 이내에 가능합니다."),
    ("doc-2", "반품 배송비는 6,000원입니다."),
    ("doc-3", "환불은 검수 후 3일 이내에 처리됩니다."),
]
QUERY = "반품 환불은 언제 처리되나요?"


def build_prompt(query, candidates):
    lines = [f"- {doc_id}: {text}" for doc_id, text in candidates]
    return (
        f"질의: {query}\n"
        "아래 문서를 질의와의 관련도 순으로 정렬하세요. 관련 없는 문서는 제외하세요.\n"
        "반드시 JSON 배열로만 답하세요. 예: [\"doc-3\", \"doc-1\"]\n"
        + "\n".join(lines)
    )


def parse_order(text, valid_ids, fallback):
    """LLM 출력에서 ID 배열을 파싱하고 검증한다. 실패하면 fallback 순서."""
    try:
        start, end = text.find("["), text.rfind("]")
        if start == -1 or end == -1:
            raise ValueError("JSON 배열 없음")
        order = json.loads(text[start:end + 1])
        if not isinstance(order, list):
            raise ValueError("배열이 아님")
    except (ValueError, json.JSONDecodeError):
        return list(fallback), "fallback"

    valid = set(valid_ids)
    seen, cleaned = set(), []
    for doc_id in order:
        if isinstance(doc_id, str) and doc_id in valid and doc_id not in seen:
            seen.add(doc_id)
            cleaned.append(doc_id)
    for doc_id in fallback:
        if doc_id not in seen:
            cleaned.append(doc_id)
    return cleaned, "llm"


def llm_rerank(query, candidates, mock):
    valid_ids = [doc_id for doc_id, _ in candidates]
    response = llm.chat(build_prompt(query, candidates), system="너는 검색 결과 리랭커다.", mock=mock)
    order, source = parse_order(response.text, valid_ids, valid_ids)
    return order, source, response


valid_mock = '["doc-3", "doc-0", "doc-2"]'
order, source, response = llm_rerank(QUERY, CANDIDATES, valid_mock)
print("[1] 정상 JSON")
print("  LLM 원문:", response.text)
print("  순서:", order, f"(source={source}, mock={response.mock})")

bad_mock = "doc-3, doc-0 순서로 관련 있습니다."
order2, source2, _ = llm_rerank(QUERY, CANDIDATES, bad_mock)
print("\n[2] JSON 이 아닌 출력 — 폴백")
print("  LLM 원문:", bad_mock)
print("  순서:", order2, f"(source={source2})")

fake_id_mock = '["doc-99", "doc-3", "doc-3", "doc-0"]'
order3, source3, _ = llm_rerank(QUERY, CANDIDATES, fake_id_mock)
print("\n[3] 없는 ID·중복 — 검증 후 보충")
print("  원문:", fake_id_mock)
print("  순서:", order3, f"(source={source3})")

print("""
[읽을 것]
 - LLM 에는 원문이 아니라 ID 를 반환하게 한다. 파싱과 검증이 쉬워진다.
 - 존재하지 않는 ID, 중복, 누락을 반드시 검증한다. 누락분은 원래 순위로 보충한다.
 - 파싱 실패 시 1차 순위로 폴백한다. 리랭킹 실패가 검색 전체 실패가 되면 안 된다.
 - mock 은 예제를 결정적으로 만들기 위한 것이다. 실제 모델에서는 temperature·버전을 기록한다.
 - 후보를 10~20개로 유지한다. 목록이 길면 LLM 이 뒤쪽을 무시할 수 있다.""")
