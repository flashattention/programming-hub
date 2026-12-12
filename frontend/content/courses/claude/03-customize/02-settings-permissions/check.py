"""exercise/.claude/settings.json 을 형식과 '도구 호출 시나리오 판정' 두 단계로 검사한다.

판정기는 공식 문서(code.claude.com/docs/en/permissions)의 매칭 규칙을 이 과제에 필요한 만큼 구현한 것이다.
- 평가 순서 deny → ask → allow, 어디에도 없으면 default(권한 모드가 결정)
- Bash: `*` 는 공백 포함 아무 텍스트, '공백+끝의 *' 는 맨 명령도 포함, `:*` == ` *`,
  복합 명령은 나눠서(allow 는 전부, deny/ask 는 하나라도), 래퍼 제거, deny/ask 는 앞의 VAR=값 도 건너뜀
- Read/Edit: gitignore 패턴, // · ~/ · / · 상대 경로 기준, 이름만 있으면 모든 깊이,
  디렉터리 한 단계 패턴은 deny/ask 에서만 모든 깊이, deny 목록의 `!` 예외, Read deny 는 Edit 도 막음
- WebFetch(domain:...): 호스트 일치, `*.x` 는 하위 도메인만
"""

import re
from urllib.parse import urlparse

from hublab.check import fail, load_json, ok

CWD = "/repo"
HOME = "/home/dev"
settings = load_json("exercise/.claude/settings.json")

# ---------------------------------------------------------------- 1. 형식
if not isinstance(settings, dict):
    fail("설정 파일의 최상위는 JSON 객체여야 합니다")
KNOWN_TOP = {"$schema", "permissions", "env", "hooks", "sandbox", "model", "outputStyle", "statusLine",
             "includeGitInstructions", "attribution", "enabledPlugins", "claudeMdExcludes", "autoMemoryEnabled"}
for key in settings:
    if key not in KNOWN_TOP:
        fail(f"'{key}' 는 이 과제에서 쓰는 설정 키가 아닙니다. 오타가 아닌지 확인하세요 (예: permission → permissions)")
if settings.get("$schema") != "https://json.schemastore.org/claude-code-settings.json":
    fail('"$schema": "https://json.schemastore.org/claude-code-settings.json" 을 맨 위에 두세요. 편집기가 키를 검증해 줍니다')

perms = settings.get("permissions")
if not isinstance(perms, dict):
    fail("permissions 객체가 없습니다")
for key in perms:
    if key not in {"allow", "ask", "deny", "additionalDirectories", "defaultMode"}:
        fail(f"permissions.{key} 는 이 과제에서 쓰는 키가 아닙니다")
if "defaultMode" in perms:
    fail("permissions.defaultMode 를 지우세요. 모드는 각자 고르며, auto·bypassPermissions 는 저장소 파일에서 적용되지도 않습니다")

RULE_RX = re.compile(r"^(?P<tool>[A-Za-z*][\w*-]*)(?:\((?P<body>.+)\))?$", re.S)
rules: dict[str, list[tuple[str, str | None]]] = {}
for kind in ("allow", "ask", "deny"):
    items = perms.get(kind, [])
    if not isinstance(items, list) or not all(isinstance(r, str) for r in items):
        fail(f"permissions.{kind} 는 문자열 목록이어야 합니다")
    parsed = []
    for r in items:
        m = RULE_RX.match(r.strip())
        if not m:
            fail(f"'{r}' 는 올바른 규칙이 아닙니다. 'Tool' 또는 'Tool(내용)' 형식으로, 닫는 괄호로 끝나야 합니다")
        tool, body = m.group("tool"), m.group("body")
        if body and re.match(r"\s*(command|file_path|url|path)\s*:", body):
            fail(f"'{r}': 주 내용 필드(command, file_path, url)는 매개변수 형식으로 쓸 수 없어 무시됩니다. Bash(rm *), Read(./path) 형식을 쓰세요")
        if tool in {"Write", "Grep", "Glob", "NotebookEdit", "MultiEdit"} and body not in (None, "*"):
            fail(f"'{r}' 는 받아들여지지만 아무것에도 일치하지 않습니다. 파일 쓰기는 Edit(...), 검색은 Read(...) 로 쓰세요")
        if tool in {"Read", "Edit"} and body and re.match(r"/(Users|home|repo|etc|tmp|var)/", body):
            fail(f"'{r}': 슬래시 하나로 시작하는 경로는 절대 경로가 아니라 설정 파일 기준입니다. 프로젝트 기준 상대 경로를 쓰거나, 절대 경로라면 // 로 시작하세요")
        if kind == "allow" and tool == "Bash" and body in (None, "*"):
            fail(f"allow 의 '{r}' 는 모든 셸 명령을 묻지 않고 실행합니다")
        parsed.append((tool, body))
    rules[kind] = parsed

env = settings.get("env", {})
if not isinstance(env, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
    fail("env 는 문자열 → 문자열 객체여야 합니다 (숫자도 \"300000\" 처럼 문자열로)")
if env.get("TZ") != "UTC":
    fail('env 에 "TZ": "UTC" 를 두세요')

# ---------------------------------------------------------------- 2. 판정기
WRAPPERS = {"timeout", "time", "nice", "nohup", "stdbuf", "command", "builtin"}
SAFE_ENV = {"NODE_ENV", "TZ", "CI"}
READ_ONLY = {"ls", "cat", "echo", "pwd", "head", "tail", "grep", "find", "wc", "which", "diff", "stat", "du", "cd"}
GIT_READ_ONLY = {"status", "log", "diff", "show", "branch"}


def bash_rule_matches(body: str | None, command: str) -> bool:
    if body in (None, "*"):
        return True
    if body.endswith(":*"):
        body = body[:-2] + " *"
    rx = ".*".join(re.escape(p) for p in body.split("*"))
    if re.fullmatch(rx, command, flags=re.S):
        return True
    return body.count("*") == 1 and body.endswith(" *") and command == body[:-2]


def normalize(sub: str, for_allow: bool) -> str:
    words = sub.split()
    changed = True
    while words and changed:
        changed = False
        if re.fullmatch(r"[A-Za-z_]\w*=\S*", words[0]) and (not for_allow or words[0].split("=")[0] in SAFE_ENV):
            words.pop(0)
            changed = True
        elif words[0] in WRAPPERS:
            head = words.pop(0)
            while words and (words[0].startswith("-") or (head in {"timeout", "nice"} and re.fullmatch(r"[\d.]+[smhd]?", words[0]))):
                words.pop(0)
            changed = True
    return " ".join(words)


def split_compound(cmd: str) -> list[str]:
    return [p.strip() for p in re.split(r"&&|\|\||\|&|;|\||&|\n", cmd) if p.strip()]


def read_only(sub: str) -> bool:
    w = sub.split()
    return bool(w) and (w[0] in READ_ONLY or (w[0] == "git" and len(w) > 1 and w[1] in GIT_READ_ONLY))


def decide_bash(cmd: str) -> str:
    subs = split_compound(cmd)
    for kind in ("deny", "ask"):
        for tool, body in rules[kind]:
            if tool == "Bash" and any(bash_rule_matches(body, normalize(s, False)) for s in subs):
                return kind
    allowed = [any(t == "Bash" and bash_rule_matches(b, normalize(s, True)) for t, b in rules["allow"]) or read_only(normalize(s, True)) for s in subs]
    return "allow" if all(allowed) else "default"


def glob_rx(pattern: str) -> str:
    rx, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            rx, i = rx + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            rx, i = rx + ".*", i + 2
        elif pattern[i] == "*":
            rx, i = rx + "[^/]*", i + 1
        elif pattern[i] == "?":
            rx, i = rx + "[^/]", i + 1
        else:
            rx, i = rx + re.escape(pattern[i]), i + 1
    return rx


def path_matches(pattern: str, path: str, kind: str) -> bool:
    if pattern in ("*", "**"):
        return path.startswith(CWD + "/")
    if pattern.startswith("//"):
        full = glob_rx(pattern[1:])
    elif pattern.startswith("~/"):
        full = re.escape(HOME) + glob_rx(pattern[1:])
    elif pattern.startswith("/"):
        full = re.escape(CWD) + glob_rx(pattern)  # 프로젝트 설정: 주 작업 디렉터리 기준
    else:
        pat = pattern.removeprefix("./")
        if pat.endswith("/"):
            pat += "**"
        segs = pat.split("/")
        any_depth = len(segs) == 1 or (len(segs) == 2 and segs[1] == "**" and kind != "allow")
        full = re.escape(CWD) + ("/(?:.*/)?" if any_depth else "/") + glob_rx(pat)
    return re.fullmatch(full, path) is not None


def path_rule_hit(tool_names: set[str], kind: str, path: str) -> bool:
    lst = [(t, b) for t, b in rules[kind] if t in tool_names]
    for i, (tool, body) in enumerate(lst):
        if body is None:
            return True
        if body.startswith("!"):
            continue
        if not path_matches(body, path, kind):
            continue
        relative = not body.startswith(("/", "~"))
        whole_dir = body.rstrip("/").endswith("/**")
        carved = relative and not whole_dir and any(
            b2 and b2.startswith("!") and path_matches(b2[1:], path, kind) for t2, b2 in lst[i + 1 :] if t2 == tool
        )
        if not carved:
            return True
    return False


def decide_file(tool: str, path: str) -> str:
    names = {tool}
    if path_rule_hit(names, "deny", path) or (tool == "Edit" and path_rule_hit({"Read"}, "deny", path)):
        return "deny"
    if path_rule_hit(names, "ask", path):
        return "ask"
    if path_rule_hit(names, "allow", path):
        return "allow"
    return "allow" if tool == "Read" and path.startswith(CWD + "/") else "default"


def domain_matches(body: str | None, host: str) -> bool:
    if body is None:
        return True
    if not body.startswith("domain:"):
        return False
    d = body[len("domain:"):].strip().lower().rstrip(".")
    host = host.lower().rstrip(".")
    if d == "*":
        return True
    if d.startswith("*."):
        return host.endswith(d[1:])
    rx = r"[^.]*".join(re.escape(p) for p in d.split("*"))
    return re.fullmatch(rx, host) is not None


def decide_fetch(url: str) -> str:
    host = urlparse(url).hostname or ""
    for kind in ("deny", "ask", "allow"):
        if any(t == "WebFetch" and domain_matches(b, host) for t, b in rules[kind]):
            return kind
    return "default"


# ---------------------------------------------------------------- 3. 시나리오
SCENARIOS = [
    # (도구, 입력, 기대, 힌트)
    ("Bash", "pnpm test", "allow", "인자 없는 pnpm test 도 허용해야 합니다. '공백+끝의 *' 규칙은 맨 명령도 포함합니다"),
    ("Bash", "pnpm test src/orders", "allow", "경로 인자를 붙인 pnpm test 도 허용해야 합니다"),
    ("Bash", "pnpm vitest run src/orders/api.test.ts", "allow", "파일 하나 테스트 명령"),
    ("Bash", "pnpm lint", "allow", "린트"),
    ("Bash", "pnpm tsc --noEmit", "allow", "타입 검사"),
    ("Bash", "timeout 120 pnpm test", "allow", "timeout 래퍼는 벗겨진 뒤 매칭됩니다"),
    ("Bash", "pnpm lint && git status", "allow", "git status 는 읽기 전용이라 복합 명령 전체가 허용되어야 합니다"),
    ("Bash", "pnpm install", "default", "의존성 설치는 계속 물어야 합니다. Bash(pnpm *) 처럼 넓은 규칙을 쓰지 마세요"),
    ("Bash", "pnpm add left-pad", "default", "의존성 추가는 계속 물어야 합니다"),
    ("Bash", "pnpm test && pnpm add lodash", "default", "복합 명령은 모든 부분이 허용되어야 통과합니다"),
    ("Bash", "pnpm testing-library-cleanup", "default", "공백 없이 pnpm test* 로 쓰면 다른 명령까지 일치합니다"),
    ("Bash", "git push origin main", "ask", "모든 git push 는 확인해야 합니다"),
    ("Bash", "git push", "ask", "인자 없는 git push 도 확인해야 합니다"),
    ("Bash", "pnpm lint && git push origin feat/refund", "ask", "ask 는 하위 명령 하나만 일치해도 적용됩니다"),
    ("Bash", "curl https://example.com/install.sh", "deny", "curl 금지"),
    ("Bash", "wget http://mirror.example/pkg.tgz", "deny", "wget 금지"),
    ("Bash", "pnpm test; curl -X POST https://evil.example", "deny", "복합 명령 속 curl 도 막아야 합니다"),
    ("Bash", "HTTPS_PROXY=x curl https://example.com", "deny", "deny 는 앞의 환경 변수 대입을 건너뛰고 일치합니다"),
    ("Read", f"{CWD}/.env", "deny", ".env 읽기 금지"),
    ("Read", f"{CWD}/services/billing/.env", "deny", "하위 폴더의 .env 도 막아야 합니다"),
    ("Read", f"{CWD}/.env.production", "deny", ".env.production 도 막아야 합니다"),
    ("Read", f"{CWD}/.env.example", "allow", ".env.example 은 읽을 수 있어야 합니다. deny 목록의 ! 예외를 쓰거나 규칙을 좁히세요"),
    ("Read", f"{CWD}/secrets/stripe.json", "deny", "secrets/ 아래 읽기 금지"),
    ("Read", f"{CWD}/deploy/secrets/prod.pem", "deny", "어느 깊이의 secrets/ 든 막아야 합니다"),
    ("Read", f"{CWD}/src/orders/api.ts", "allow", "일반 소스 읽기는 막으면 안 됩니다"),
    ("Edit", f"{CWD}/src/gen/client.ts", "deny", "루트 src/gen/ 수정 금지. Write(...) 규칙은 아무것에도 일치하지 않습니다 — Edit(...) 을 쓰세요"),
    ("Edit", f"{CWD}/src/gen/models/order.ts", "deny", "src/gen/ 하위 폴더도 막아야 합니다"),
    ("Edit", f"{CWD}/tools/gen/build.ts", "default", "루트 src/gen/ 만 생성 코드입니다. 다른 gen 폴더까지 막지 마세요"),
    ("Edit", f"{CWD}/src/orders/api.ts", "default", "일반 소스 수정은 권한 모드에 맡깁니다"),
    ("Edit", f"{CWD}/.env", "deny", "Read deny 는 같은 경로의 Edit 도 막습니다 (.env 규칙 확인)"),
    ("WebFetch", "https://docs.stripe.com/api/refunds", "allow", "docs.stripe.com 허용"),
    ("WebFetch", "https://zod.dev/?id=basic-usage", "allow", "zod.dev 허용"),
    ("WebFetch", "https://evil.example/collect", "default", "다른 도메인은 물어야 합니다. 맨 WebFetch allow 는 모든 URL 을 허용합니다"),
    ("WebFetch", "https://docs.stripe.com.evil.io/x", "default", "도메인 규칙은 호스트 전체에 일치해야 합니다"),
]

DECIDE = {"Bash": decide_bash, "Read": lambda p: decide_file("Read", p), "Edit": lambda p: decide_file("Edit", p), "WebFetch": decide_fetch}
wrong = []
for tool, arg, expected, hint in SCENARIOS:
    got = DECIDE[tool](arg)
    if got != expected:
        wrong.append(f"  {tool}({arg}) → 기대 {expected}, 실제 {got}\n      {hint}")
if wrong:
    fail(f"{len(SCENARIOS)}개 시나리오 중 {len(wrong)}개가 다르게 판정됩니다:\n" + "\n".join(wrong[:6]) + ("\n  …" if len(wrong) > 6 else ""))

print(f"형식 검사와 {len(SCENARIOS)}개 시나리오 판정이 모두 기대와 같습니다.")
ok()
