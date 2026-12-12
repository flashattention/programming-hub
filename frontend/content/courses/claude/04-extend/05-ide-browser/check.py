"""브라우저 QA 브리프가 재현 가능한 구조를 갖췄는지 검사한다.

구역·시나리오·단계·확인 항목·data-testid·증거·금지 항목을 보고,
참조한 선택자가 orders.html 에 실제로 있는지 확인한다.
"""

import re
from hublab.check import fail, ok, read

BRIEF = "exercise/qa/BRIEF.md"
HTML = "exercise/qa/orders.html"

text = read(BRIEF)
if "TODO" in text:
    fail("BRIEF.md 에 아직 TODO 가 남아 있습니다. 모든 구역을 자기 문장으로 채우세요")

testids = set(re.findall(r'data-testid="([^"]+)"', read(HTML)))
if len(testids) < 6:
    fail("orders.html 에서 data-testid 를 6개 이상 찾지 못했습니다. 파일을 확인하세요")


def section(keyword: str) -> str:
    match = re.search(rf"^##\s+[^\n]*{re.escape(keyword)}[^\n]*\n(.*?)(?=^##\s|\Z)", text, flags=re.S | re.M)
    if not match:
        fail(f"'## {keyword}' 구역이 없습니다")
    return match.group(1).strip()


env = section("환경")
if "`pnpm dev`" not in env:
    fail("환경 구역에 개발 서버 명령을 `pnpm dev` 처럼 백틱으로 적으세요")
if "http://localhost:3000" not in env:
    fail("환경 구역에 http://localhost:3000 주소가 없습니다")
if "qa-user@example.test" not in env:
    fail("환경 구역에 테스트 계정 qa-user@example.test 를 적으세요")
if "1280x800" not in env:
    fail("환경 구역에 기본 뷰포트 1280x800 을 적으세요")

urls = re.findall(r"https?://[^\s)\]]+", text)
for url in urls:
    if not url.startswith("http://localhost:3000"):
        fail(f"브리프에 로컬이 아닌 URL 이 있습니다: {url}. 프로덕션 주소 대신 localhost 만 쓰세요")

scenarios = re.findall(r"^##\s+(시나리오[^\n]*)\n(.*?)(?=^##\s|\Z)", text, flags=re.S | re.M)
if len(scenarios) < 3:
    fail(f"시나리오가 {len(scenarios)}개입니다. 3개 이상 필요합니다")

REQUIRED = {"pending": "order-row", "빈": "empty-state", "결제": "checkout-button"}
for title, body in scenarios:
    if "- 시작 URL:" not in body:
        fail(f"'{title}' 에 '- 시작 URL:' 줄이 없습니다")
    start = re.search(r"^-\s*시작 URL:\s*(\S+)", body, flags=re.M)
    if not start or not start.group(1).startswith("/"):
        fail(f"'{title}' 의 시작 URL 은 '/' 로 시작하는 경로여야 합니다")

    steps = re.findall(r"^\s*\d+\.\s+\S", body, flags=re.M)
    if len(steps) < 3:
        fail(f"'{title}' 의 단계가 {len(steps)}개입니다. 3단계 이상으로 나누세요")

    head = body.split("- 증거")[0]
    checks = [line for line in re.findall(r"^\s*[-*]\s+\S.*$", head, flags=re.M) if "시작 URL" not in line]
    if len(checks) < 2:
        fail(f"'{title}' 의 확인 항목이 {len(checks)}개입니다. 2개 이상으로 쓰세요")

    used = set(re.findall(r'data-testid="([^"]+)"', body))
    if not used:
        fail(f"'{title}' 에 data-testid 선택자가 없습니다. 텍스트 대신 안정적인 선택자를 쓰세요")
    missing = used - testids
    if missing:
        fail(f"'{title}' 가 orders.html 에 없는 선택자를 참조합니다: {sorted(missing)}")

    if "스크린샷" not in body or "콘솔" not in body:
        fail(f"'{title}' 의 증거에 스크린샷과 콘솔이 모두 들어가야 합니다")

    for keyword, required_id in REQUIRED.items():
        if keyword in title and required_id not in used:
            fail(f"'{title}' 는 data-testid=\"{required_id}\" 를 확인해야 합니다")

common = section("공통 증거")
if "스크린샷" not in common or "콘솔" not in common:
    fail("공통 증거 구역에 스크린샷과 콘솔 저장 방법을 적으세요")

banned = section("금지")
for word, message in (
    ("프로덕션", "프로덕션 URL 을 열지 않는다는 항목이 없습니다"),
    ("결제", "실제 결제를 실행하지 않는다는 항목이 없습니다"),
    ("고객", "고객 PII 를 남기지 않는다는 항목이 없습니다"),
):
    if word not in banned:
        fail(f"금지 구역: {message}")

ok()
