"""QA 브리프가 브라우저 검증에 필요한 요소를 갖췄는지 검사합니다.

좋은 예와 나쁜 예를 같은 린터로 비교합니다.
"""

from __future__ import annotations

import re

GOOD = """## 환경
- 개발 서버: `pnpm dev`
- 주소: http://localhost:3000
- 계정: qa-user@example.test
- 뷰포트: 1280x800

## 시나리오 1: pending 필터
- 시작 URL: /orders
- 단계
  1. 상태 필터를 연다.
  2. pending 을 고른다.
  3. 적용을 누른다.
- 확인
  - `data-testid="order-row"` 가 2개다.
  - `data-testid="order-status"` 가 모두 pending 이다.
- 증거: 스크린샷과 콘솔 로그를 남긴다.

## 시나리오 2: 빈 상태
- 시작 URL: /orders?status=refunded
- 단계
  1. 페이지를 연다.
  2. 새로고침한다.
  3. 필터를 확인한다.
- 확인
  - `data-testid="empty-state"` 가 보인다.
  - 콘솔에 오류가 없다.
- 증거: 스크린샷을 남긴다.

## 시나리오 3: 결제 버튼 비활성
- 시작 URL: /orders/A-1002
- 단계
  1. 주문 상세를 연다.
  2. 상태를 확인한다.
  3. 결제 버튼을 찾는다.
- 확인
  - `data-testid="checkout-button"` 이 disabled 다.
  - `data-testid="order-status"` 가 pending 이다.
- 증거: 스크린샷과 콘솔 로그를 남긴다.

## 공통 증거
- 스크린샷: reports/screens/
- 콘솔: 브라우저 콘솔 오류 전체

## 금지
- 프로덕션 URL 을 열지 않는다.
- 실제 결제를 실행하지 않는다.
- 고객 PII 를 스크린샷에 남기지 않는다.
"""

BAD = """## 환경
- 알아서 실행

## 시나리오
- 화면이 잘 나오는지 본다.

## 금지
- 없다
"""


def section(text: str, keyword: str) -> str:
    match = re.search(rf"^##\s+[^\n]*{keyword}[^\n]*\n(.*?)(?=^##\s|\Z)", text, flags=re.S | re.M)
    return match.group(1).strip() if match else ""


def lint(text: str, testids: set[str]) -> list[str]:
    problems: list[str] = []
    env = section(text, "환경")
    if not env:
        problems.append("환경 구역이 없습니다")
    if "localhost" not in env:
        problems.append("로컬 주소가 없습니다")
    if "`" not in env:
        problems.append("개발 서버 명령이 백틱으로 없습니다")

    scenarios = re.findall(r"^##\s+시나리오[^\n]*\n(.*?)(?=^##\s|\Z)", text, flags=re.S | re.M)
    if len(scenarios) < 3:
        problems.append(f"시나리오가 {len(scenarios)}개입니다. 3개 이상 필요합니다")
    for i, body in enumerate(scenarios, 1):
        steps = re.findall(r"^\s*\d+\.\s+\S", body, flags=re.M)
        if len(steps) < 3:
            problems.append(f"시나리오 {i}: 단계가 3개 미만입니다")
        checks = re.findall(r"^\s*[-*]\s+\S", body.split("- 증거")[0], flags=re.M)
        if len(checks) < 2:
            problems.append(f"시나리오 {i}: 확인 항목이 2개 미만입니다")
        used = set(re.findall(r'data-testid="([^"]+)"', body))
        if not used:
            problems.append(f"시나리오 {i}: data-testid 선택자가 없습니다")
        missing = used - testids
        if missing:
            problems.append(f"시나리오 {i}: HTML 에 없는 선택자 {sorted(missing)}")
        if "스크린샷" not in body:
            problems.append(f"시나리오 {i}: 스크린샷 증거가 없습니다")

    banned = section(text, "금지")
    for word in ("프로덕션", "결제", "고객"):
        if word not in banned:
            problems.append(f"금지 구역에 '{word}' 항목이 없습니다")
    return problems


TESTIDS = {"order-row", "order-status", "empty-state", "checkout-button"}

for label, text in (("좋은 예", GOOD), ("나쁜 예", BAD)):
    print(f"== {label} ==")
    problems = lint(text, TESTIDS)
    if problems:
        for problem in problems:
            print("  ❌", problem)
    else:
        print("  ✅ 통과")
    print()
