"""exercise/PLAN.md 가 Claude 에게 넘길 수 있는 계획서인지 구조로 검사한다.

내용의 옳고 그름이 아니라 '검증 가능한 작은 단계'라는 형식을 갖췄는지 본다.
"""

import re

from hublab.check import fail, ok, read

text = read("exercise/PLAN.md")

if "TODO" in text:
    fail("아직 TODO 가 남아 있습니다. 모든 구역을 채우세요")

sections: dict[str, str] = {}
for m in re.finditer(r"^##\s+(.+?)\s*\n(.*?)(?=^##\s|\Z)", text, flags=re.S | re.M):
    sections[m.group(1).strip()] = m.group(2).strip()


def section(keyword: str) -> str:
    for title, body in sections.items():
        if keyword in title:
            return body
    fail(f"'## {keyword}' 구역이 없습니다")


def bullets(body: str) -> list[str]:
    return re.findall(r"^\s*[-*]\s+(\S.*)$", body, flags=re.M)


def has_command(s: str) -> bool:
    """백틱 안에 실행할 수 있는 명령처럼 보이는 것이 있는가."""
    return any(re.match(r"(pytest|ruff|python|npm|pnpm|make|uv|git|curl)\b", c.strip()) for c in re.findall(r"`([^`\n]+)`", s))


goal = section("목표")
if len(goal) < 30:
    fail(f"'목표'가 너무 짧습니다({len(goal)}자). 무엇이 달라지는지 한두 문장으로 쓰세요")

files = [b for b in bullets(section("변경할 파일")) if re.search(r"[\w-]+/[\w./-]+\.\w+", b)]
if len(files) < 2:
    fail(f"'변경할 파일'에 경로가 {len(files)}개뿐입니다. src/orders/api.py 같은 경로를 2개 이상 목록으로 적으세요")

# 단계: '1. ' 로 시작하는 줄부터 다음 번호 전까지가 한 단계
steps_body = section("단계")
steps = re.findall(r"^\s*\d+\.\s+(.*?)(?=^\s*\d+\.\s|\Z)", steps_body, flags=re.S | re.M)
if len(steps) < 3:
    fail(f"'단계'가 {len(steps)}개입니다. 한 번에 검증할 수 있는 작은 단계 3개 이상으로 나누세요('1. ', '2. ' 형식)")
for i, step in enumerate(steps, 1):
    if len(step.strip()) < 20:
        fail(f"{i}단계가 너무 짧습니다. 무엇을 하는지 구체적으로 쓰세요")
    if not has_command(step):
        fail(f"{i}단계에 확인 명령이 없습니다. 그 단계가 끝났는지 알 수 있는 명령을 `pytest tests/orders` 처럼 백틱으로 적으세요")

out = bullets(section("범위 밖"))
if len(out) < 1:
    fail("'범위 밖'에 항목이 없습니다. 이번에 하지 않는 것을 1개 이상 목록으로 적으세요")

done = bullets(section("완료 기준"))
if len(done) < 2:
    fail(f"'완료 기준'이 {len(done)}개입니다. 2개 이상 목록으로 적으세요")
if not any(has_command(d) for d in done):
    fail("'완료 기준'에 실행할 명령이 없습니다. 통과·실패로 답이 나오는 명령을 백틱으로 적으세요")

ok()
