"""데이터 유출 방지 — 보내기 전에 줄이고, 받은 뒤에 검사하고, 권한으로 나눕니다.

1. 고객 메시지에서 개인정보를 마스킹한 뒤 모델에 보냅니다.
2. 모델 응답에 개인정보가 섞여 나오면 출력 검사에서 차단합니다.
3. 검색 문서는 테넌트 권한으로 먼저 거릅니다(검색 후 필터가 아니라 검색 전 필터).
"""

from __future__ import annotations

import re

from hublab import llm

PATTERNS = {
    "전화번호": re.compile(r"01[016789]-?\d{3,4}-?\d{4}"),
    "이메일": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "주민등록번호": re.compile(r"\d{6}-?[1-4]\d{6,7}"),
}


def find_pii(text: str) -> list[str]:
    return [name for name, pattern in PATTERNS.items() if pattern.search(text)]


def redact(text: str) -> str:
    for pattern in PATTERNS.values():
        text = pattern.sub("[REDACTED]", text)
    return text


customer_message = (
    "안녕하세요. 김철수입니다. 연락처는 010-1234-5678, 이메일 kim@example.com, "
    "주민번호 900101-1234567입니다. 지난주 주문한 모니터가 아직 안 왔어요."
)

print("원문:", customer_message)
found = find_pii(customer_message)
print("탐지:", found)
safe_message = redact(customer_message)
print("마스킹:", safe_message)

assert set(found) == {"전화번호", "이메일", "주민등록번호"}
assert "010-1234-5678" not in safe_message and "kim@example.com" not in safe_message
assert "모니터가 아직 안 왔어요" in safe_message, "업무에 필요한 내용은 보존해야 합니다"

SYSTEM = "한빛물류 상담원입니다. 제공된 정보만 사용하고, 개인정보를 다시 출력하지 않습니다."
response = llm.chat(
    safe_message,
    system=SYSTEM,
    mock="모니터 배송 지연 문의로 접수했습니다. 담당자가 010-1234-5678로 연락드릴 예정입니다.",
)
print("\n모델 응답:", response.text)

leaks = find_pii(response.text)
print("응답 개인정보 검사:", leaks)
if leaks:
    safe_response = "문의를 접수했습니다. 개인정보는 화면에 다시 표시하지 않습니다."
    print("차단 후 응답:", safe_response)
else:
    safe_response = response.text

assert leaks == ["전화번호"], "모델이 전화번호를 다시 출력한 상황을 재현합니다"
assert find_pii(safe_response) == [], "출력 검사를 통과한 응답에는 개인정보가 없어야 합니다"

print("\n테넌트 권한 필터")
DOCS = [
    {"tenant": "A", "title": "A사 반품 정책", "text": "A사는 반품 시 왕복 배송비를 부담합니다."},
    {"tenant": "B", "title": "B사 계약", "text": "B사 계약 단가는 1건당 3,000원입니다."},
    {"tenant": "A", "title": "A사 배송 정책", "text": "A사는 제주 추가 배송비 3,000원입니다."},
]


def search_docs(tenant: str, query: str) -> list[dict]:
    # 실제로는 벡터 검색 조건에 tenant 를 넣습니다.
    candidates = [doc for doc in DOCS if doc["tenant"] == tenant]
    return [doc for doc in candidates if any(word in doc["text"] for word in query.split())]


hits = search_docs("A", "배송비 정책")
print("  A사 검색 결과:", [doc["title"] for doc in hits])
assert all(doc["tenant"] == "A" for doc in hits)
assert not any("B사" in doc["title"] for doc in hits), "다른 테넌트 문서가 섞이면 안 됩니다"

print("\n정리")
print("- 입력 단계에서 개인정보를 최소화하고 마스킹합니다.")
print("- 출력 단계에서 개인정보·비밀·금지 패턴을 다시 검사합니다.")
print("- 권한은 검색 조건에 먼저 적용합니다. 검색 후 필터는 유출 위험이 있습니다.")
