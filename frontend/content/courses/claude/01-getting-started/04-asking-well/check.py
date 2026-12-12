"""exercise/prompt.md 가 '맥락 · 목표 · 검증 기준'을 갖춘 요청인지 구조로 검사한다.

정답 문장을 요구하지 않는다. 각 구역이 있는지, 채워졌는지, 필수 요소(파일 참조·제약·실행 가능한 확인)가 있는지만 본다.
"""

import re

from hublab.check import fail, ok, read

text = read("exercise/prompt.md")
text = re.sub(r"<!--.*?-->", "", text, flags=re.S)  # 안내 주석은 채점에서 제외

if "TODO" in text:
    fail("아직 TODO 가 남아 있습니다. 세 구역을 모두 자기 문장으로 채우세요")

# '## 제목' 단위로 구역을 나눈다
sections: dict[str, str] = {}
for m in re.finditer(r"^##\s+(.+?)\s*\n(.*?)(?=^##\s|\Z)", text, flags=re.S | re.M):
    sections[m.group(1).strip()] = m.group(2).strip()


def section(keyword: str) -> str:
    for title, body in sections.items():
        if keyword in title:
            return body
    fail(f"'## {keyword}' 구역이 없습니다. 제목에 '{keyword}' 이(가) 들어간 구역을 만드세요")


context, goal, verify = section("맥락"), section("목표"), section("검증")

for name, body, minimum in (("맥락", context, 40), ("목표", goal, 40), ("검증 기준", verify, 30)):
    if len(body) < minimum:
        fail(f"'{name}' 구역이 너무 짧습니다({len(body)}자). Claude 가 코드만 봐서는 알 수 없는 내용을 {minimum}자 이상 쓰세요")

# 맥락: 파일을 @경로 로 넘기고, 증상을 구체적인 값으로 적었는가
if not re.search(r"@[\w./-]+\.py\b", context):
    fail("'맥락' 구역에 @경로 형식의 파일 참조가 없습니다. 예: @src/orders/pricing.py")
if not re.search(r"\d", context):
    fail("'맥락' 구역에 구체적인 값이 없습니다. 어떤 입력에서 어떤 결과가 나오는지 숫자로 적으세요(티켓 참고)")

# 목표: 범위·제약을 적었는가
if not re.search(r"(않|말|마세요|금지|제외|하지|건드리|유지|만 )", goal):
    fail("'목표' 구역에 제약이나 범위가 없습니다. 건드리면 안 되는 파일이나 지켜야 할 규칙을 적으세요")
if "shipping" not in goal:
    fail("'목표' 구역에 수정하면 안 되는 파일(src/orders/shipping.py)이 빠졌습니다. SCENARIO.md 의 '여러분이 아는 것'을 다시 보세요")

# 검증 기준: 목록으로, 실행 가능한 명령과 함께
items = re.findall(r"^\s*(?:[-*]|\d+\.)\s+\S", verify, flags=re.M)
if len(items) < 2:
    fail(f"'검증 기준'은 목록 항목이 2개 이상이어야 합니다(현재 {len(items)}개). '- ' 로 시작하는 줄로 쓰세요")
commands = re.findall(r"`([^`\n]+)`", verify)
if not any(re.search(r"\b(pytest|python|npm|make|uv)\b", c) for c in commands):
    fail("'검증 기준'에 실행할 명령이 없습니다. 통과·실패가 나오는 명령을 `백틱` 으로 감싸 적으세요. 예: `pytest tests/test_pricing.py`")

# 길이: 길다고 좋은 요청이 아니다
length = len(text.strip())
if length > 1500:
    fail(f"요청이 너무 깁니다({length}자). Claude 가 코드에서 스스로 찾을 수 있는 내용은 빼고 1500자 안으로 줄이세요")

ok()
