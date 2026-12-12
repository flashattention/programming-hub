"""exercise/ 의 CLAUDE.md · .claude/rules/api.md · CLAUDE.local.md 를 강의의 기준으로 검사한다.

정답 문장을 요구하지 않는다. 길이, 필수 구역과 명령, 금지 패턴, paths 패턴의 실제 일치 여부를 본다.
"""

import re

from hublab.check import fail, frontmatter, ok, read

BASE = "exercise/"
claude_md = read(BASE + "CLAUDE.md")
local_md = read(BASE + "CLAUDE.local.md")
rule_meta, rule_body = frontmatter(BASE + ".claude/rules/api.md")

for name, text in (("CLAUDE.md", claude_md), ("CLAUDE.local.md", local_md), (".claude/rules/api.md", rule_body)):
    if "TODO" in text:
        fail(f"{name} 에 아직 TODO 가 남아 있습니다")

# ---- 1. 길이: 짧아야 지켜진다
lines = claude_md.strip().splitlines()
if len(lines) > 50:
    fail(f"CLAUDE.md 가 {len(lines)}줄입니다. 50줄 이하로 줄이세요 (공식 권장은 200줄 미만이지만, 이 프로젝트의 사실은 훨씬 짧게 담깁니다)")

# ---- 2. 구역: 제목 단위로 나눈다
sections: dict[str, str] = {}
for m in re.finditer(r"^#{1,3}\s+(.+?)\s*\n(.*?)(?=^#{1,3}\s|\Z)", claude_md, flags=re.S | re.M):
    sections[m.group(1)] = m.group(2)


def section(*keywords: str) -> str:
    for title, body in sections.items():
        if any(k.lower() in title.lower() for k in keywords):
            return body
    fail(f"제목에 '{keywords[0]}' 이(가) 들어간 구역이 없습니다 (예: '# {keywords[0]}')")


commands = section("명령", "Commands")
section("규칙", "컨벤션", "Conventions")
gotchas = section("주의", "함정", "Gotchas")

for cmd, why in (
    ("pnpm install", "설치 명령"),
    ("pnpm vitest run", "테스트 파일 하나만 실행하는 명령 — 이것이 있어야 Claude 가 전체 스위트를 매번 돌리지 않습니다"),
    ("pnpm tsc --noEmit", "타입 검사 명령"),
    ("pnpm lint", "린트 명령"),
):
    if cmd not in commands:
        fail(f"'명령' 구역에 {why}이(가) 없습니다: `{cmd}`")
if not re.search(r"pnpm vitest run\s+\S", commands):
    fail("`pnpm vitest run` 뒤에 파일 경로 자리를 보여 주세요. 예: `pnpm vitest run path/to/file.test.ts`")

if "DATABASE_URL" not in gotchas:
    fail("'주의' 구역에 통합 테스트가 DATABASE_URL 을 필요로 한다는 사실이 없습니다")
if "legacy" not in gotchas:
    fail("'주의' 구역에 src/legacy/ 가 운영 중이지만 따라 하면 안 되는 코드라는 사실이 없습니다")
if "amount_cents" not in claude_md:
    fail("결제 금액을 정수 센트(amount_cents)로 다룬다는 팀 결정이 빠졌습니다. 코드만 봐서는 알 수 없는 사실입니다")
if "errors.ts" not in claude_md:
    fail("에러 헬퍼(src/lib/errors.ts) 규칙이 빠졌습니다")

# ---- 3. 빼야 할 것
BANNED = [
    (r"\bnpm (install|test|run|ci)\b|\byarn (install|add|test|run)\b", "npm·yarn 명령이 남아 있습니다. pnpm 과 모순되는 지시는 Claude 가 임의로 고를 수 있습니다"),
    (r"[├└│]", "디렉터리 트리가 남아 있습니다. Claude 가 코드를 읽어 알 수 있는 내용입니다"),
    (r"IMPORTANT|!!|절대로", "강조 표시가 남아 있습니다. 강조를 늘려도 준수율은 오르지 않습니다"),
    (r"깔끔하게|적절히|좋은 코드|잘 정리|알아서", "검증할 수 없는 막연한 문장이 남아 있습니다"),
    (r"Fastify|Prisma|Node 22|TypeScript 5", "사용 기술 목록이 남아 있습니다. package.json 에서 알 수 있는 내용입니다"),
    (r"5433|짧게", "개인 설정이 CLAUDE.md 에 남아 있습니다. CLAUDE.local.md 로 옮기세요"),
    (r"openapi\.yaml|zod", "API 핸들러 전용 규칙이 CLAUDE.md 에 남아 있습니다. .claude/rules/api.md 로 옮기세요"),
]
for pattern, why in BANNED:
    if re.search(pattern, claude_md):
        fail(f"CLAUDE.md: {why}")

steps = re.findall(r"^\s*\d+\.\s", claude_md, flags=re.M)
if len(steps) >= 3:
    fail(f"CLAUDE.md 에 번호 매긴 절차가 {len(steps)}단계 남아 있습니다. 릴리스 같은 절차는 스킬로 옮기세요")

for name, text in (("CLAUDE.md", claude_md), ("CLAUDE.local.md", local_md), (".claude/rules/api.md", rule_body)):
    if re.search(r"sk_(test|live)_|STRIPE_TEST_KEY", text):
        fail(f"{name} 에 Stripe 키가 남아 있습니다. 비밀 값은 어떤 지시 파일에도 쓰지 않습니다")

# ---- 4. CLAUDE.local.md: 개인 설정이 옮겨졌는가
if "5433" not in local_md:
    fail("CLAUDE.local.md 에 개인 로컬 DB 포트(5433)를 옮기세요")

# ---- 5. 규칙 파일: paths 가 실제로 의도한 파일에만 일치하는가
paths = rule_meta.get("paths")
if isinstance(paths, str):
    paths = [p.strip() for p in paths.split(",")]
if not paths or not all(isinstance(p, str) for p in paths):
    fail(".claude/rules/api.md 프런트매터에 paths 목록이 없습니다")


def expand_braces(pattern: str) -> list[str]:
    m = re.search(r"\{([^{}]*)\}", pattern)
    if not m:
        return [pattern]
    return [x for alt in m.group(1).split(",") for x in expand_braces(pattern[: m.start()] + alt + pattern[m.end() :])]


def glob_match(pattern: str, path: str) -> bool:
    """memory 문서의 paths 규칙: 슬래시 없는 패턴은 모든 깊이, '/' 로 시작하면 기준 디렉터리 고정."""
    for pat in expand_braces(pattern):
        if pat.startswith("/"):
            pat = pat[1:]
        elif "/" not in pat:
            pat = "**/" + pat
        rx, i = "", 0
        while i < len(pat):
            if pat.startswith("**/", i):
                rx, i = rx + "(?:.*/)?", i + 3
            elif pat.startswith("**", i):
                rx, i = rx + ".*", i + 2
            elif pat[i] == "*":
                rx, i = rx + "[^/]*", i + 1
            elif pat[i] == "?":
                rx, i = rx + "[^/]", i + 1
            else:
                rx, i = rx + re.escape(pat[i]), i + 1
        if re.fullmatch(rx, path):
            return True
    return False


def loads_for(path: str) -> bool:
    return any(glob_match(p, path) for p in paths)


for must in ("src/api/orders/handler.ts", "src/api/payments/refund.ts", "src/api/index.ts"):
    if not loads_for(must):
        fail(f"api.md 규칙이 {must} 를 다룰 때 로드되지 않습니다. paths = {paths}")
for must_not in ("src/web/App.tsx", "src/lib/errors.ts", "tests/api/orders.test.ts", "scripts/seed.ts"):
    if loads_for(must_not):
        fail(f"api.md 규칙이 {must_not} 에도 로드됩니다. API 핸들러에만 적용되도록 paths 를 좁히세요 (paths = {paths})")

for keyword in ("zod", "openapi.yaml"):
    if keyword not in rule_body:
        fail(f".claude/rules/api.md 본문에 '{keyword}' 규칙을 옮기세요")

ok()
