"""서브에이전트 정의 두 개를 프런트매터와 본문으로 검사한다.

이름·설명·도구 제한·모델·maxTurns, 그리고 보고 형식/절차 문구를 본다.
"""

from hublab.check import fail, frontmatter, ok, read

KNOWN = {
    "name",
    "description",
    "tools",
    "model",
    "color",
    "permissionMode",
    "maxTurns",
    "skills",
    "mcpServers",
    "hooks",
    "isolation",
    "disallowedTools",
    "background",
    "effort",
}

REVIEWER = "exercise/.claude/agents/code-reviewer.md"
FIXER = "exercise/.claude/agents/test-fixer.md"


def tools_of(meta: dict) -> set[str]:
    value = meta.get("tools")
    if value is None:
        return set()
    if isinstance(value, str):
        return {part.strip() for part in value.split(",") if part.strip()}
    if isinstance(value, list):
        return {str(part).strip() for part in value}
    fail("tools 는 쉼표로 구분한 문자열이어야 합니다")


def load(path: str, expected_name: str) -> tuple[dict, str]:
    raw = read(path)
    if "TODO" in raw:
        fail(f"{path} 에 아직 TODO 가 남아 있습니다")
    if not raw.startswith("---"):
        fail(f"{path} 의 첫 줄이 '---' 여야 프런트매터로 읽힙니다")
    meta, body = frontmatter(path)
    if meta.get("name") != expected_name:
        fail(f"{path} 의 name 은 {expected_name} 이어야 합니다. 지금은 {meta.get('name')!r} 입니다")
    unknown = set(meta) - KNOWN
    if unknown:
        fail(f"{path} 에 알 수 없는 프런트매터 필드가 있습니다: {sorted(unknown)}")
    desc = meta.get("description")
    if not isinstance(desc, str) or len(desc.strip()) < 40:
        fail(f"{path} 의 description 이 40자 미만입니다. 무엇을 하고 언제 쓰는지 쓰세요")
    if len(body.strip()) < 200:
        fail(f"{path} 의 본문이 {len(body.strip())}자입니다. 역할·절차·보고 형식을 200자 이상으로 쓰세요")
    return meta, body


def check_model(path: str, meta: dict) -> None:
    if meta.get("model") not in {"sonnet", "inherit"}:
        fail(f"{path} 의 model 은 sonnet 또는 inherit 으로 두세요. 지금은 {meta.get('model')!r} 입니다")


# ---------------------------------------------------------------- reviewer
meta, body = load(REVIEWER, "code-reviewer")
desc = meta["description"]
if "리뷰" not in desc:
    fail("code-reviewer 의 description 에 '리뷰'가 없습니다")
if "때" not in desc:
    fail("code-reviewer 의 description 에 '언제 쓰는지'('때')가 없습니다")
tools = tools_of(meta)
if tools != {"Read", "Grep", "Glob"}:
    fail(f"code-reviewer 의 tools 는 Read, Grep, Glob 정확히 세 개여야 합니다. 지금은 {sorted(tools)} 입니다")
check_model(REVIEWER, meta)
for keyword, message in (
    ("수정하지", "코드를 수정하지 않는다는 지시가 없습니다"),
    ("파일:줄", "발견 사항을 파일:줄로 쓰라는 지시가 없습니다"),
    ("심각도", "심각도를 구분하라는 지시가 없습니다"),
):
    if keyword not in body:
        fail(f"code-reviewer 본문에 '{keyword}' 관련 지시가 없습니다. {message}")

# ---------------------------------------------------------------- fixer
meta, body = load(FIXER, "test-fixer")
desc = meta["description"]
if "테스트" not in desc:
    fail("test-fixer 의 description 에 '테스트'가 없습니다")
if "실패" not in desc:
    fail("test-fixer 의 description 에 '실패'가 없습니다")
tools = tools_of(meta)
missing = {"Read", "Edit", "Bash"} - tools
if missing:
    fail(f"test-fixer 의 tools 에 {sorted(missing)} 가 빠졌습니다. 현재 {sorted(tools)}")
check_model(FIXER, meta)
turns = meta.get("maxTurns")
if not isinstance(turns, int) or isinstance(turns, bool) or not 5 <= turns <= 50:
    fail(f"test-fixer 의 maxTurns 는 5 이상 50 이하 정수여야 합니다. 지금은 {turns!r} 입니다")
for keyword, message in (
    ("실패하는 테스트", "실패하는 테스트를 먼저 재현하라는 절차가 없습니다"),
    ("최소", "최소 수정 원칙이 없습니다"),
    ("다시 실행", "수정 뒤 테스트를 다시 실행하라는 지시가 없습니다"),
    ("기대값", "기존 테스트의 기대값을 바꾸지 말라는 제약이 없습니다"),
):
    if keyword not in body:
        fail(f"test-fixer 본문에 '{keyword}' 관련 지시가 없습니다. {message}")

ok()
