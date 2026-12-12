"""CLAUDE.md 를 이 강의의 기준으로 점검하는 작은 린터.

실제 점검은 /doctor 와 /doctor prompt-audit 이 해 줍니다. 여기서는 '무엇을 빼야 하는가'의
기준을 코드로 옮겨, 어떤 줄이 왜 문제인지 눈으로 확인합니다.
"""

import re

SAMPLE = """\
# 프로젝트 안내
IMPORTANT!!! 이 프로젝트는 매우 중요합니다. 코드를 항상 깔끔하게 작성하세요.

## 구조
src/
├── api/
├── lib/
└── web/

## 명령
- 설치: npm install
- 테스트: pnpm test
- 테스트는 적절히 돌려 주세요

## 배포 절차
1. main 을 최신으로 당긴다
2. 버전을 올린다
3. CHANGELOG 를 쓴다
4. 태그를 만든다
5. 태그를 푸시한다
6. 슬랙에 공지한다

## 메모
- 결제 금액은 정수 센트(amount_cents)로만 다룬다
- STRIPE_TEST_KEY=sk_test_EXAMPLEONLY
"""

CHECKS = [
    ("강조 남발", r"IMPORTANT|!!!|절대로", "강조를 더해도 준수율은 오르지 않습니다. 길이를 줄이거나 훅으로 옮기세요"),
    ("막연한 지시", r"깔끔하게|적절히|잘 작성", "검증할 수 있게 구체적으로 쓰세요 (예: '들여쓰기 2칸')"),
    ("디렉터리 트리", r"[├└│]", "코드를 읽으면 알 수 있는 내용입니다"),
    ("비밀 값", r"sk_(test|live)_\w+|SECRET\s*=", "CLAUDE.md 는 커밋되고 모든 세션에 들어갑니다. 비밀은 어디에도 쓰지 마세요"),
    ("npm 명령", r"\bnpm (install|test|run)\b", "pnpm 명령과 모순됩니다. 모순된 지시 중 하나는 임의로 선택될 수 있습니다"),
]

problems = 0
for no, line in enumerate(SAMPLE.splitlines(), 1):
    for name, pattern, why in CHECKS:
        if re.search(pattern, line):
            problems += 1
            print(f"{no:>3}행 [{name}] {line.strip()[:40]!r}\n      → {why}")

steps = re.findall(r"^\s*\d+\.\s", SAMPLE, flags=re.M)
if len(steps) >= 5:
    problems += 1
    print(f"  ─  [절차] 번호 매긴 단계가 {len(steps)}개 → 여러 단계 절차는 스킬로 옮기면 쓸 때만 로드됩니다")

lines = SAMPLE.count("\n")
print(f"\n총 {lines}줄, 문제 {problems}건")
print("남길 만한 줄: '결제 금액은 정수 센트(amount_cents)로만 다룬다' — 코드만 봐서는 팀의 결정임을 알기 어렵습니다.")
